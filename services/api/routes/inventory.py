"""Authenticated inventory API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session

from ..auth import get_current_user
from ..database import get_db
from ..inventory_schemas import (
    ClientCreate,
    ClientResponse,
    SKUCreate,
    SKUResponse,
    InventoryAuditCreate,
    StockEntryCreate,
    StockEntryResponse,
    StockExitCreate,
    StockExitResponse,
    StockMovementResponse,
    Warehouse,
)
from ..inventory_service import (
    create_client,
    create_entry,
    create_exit,
    create_inventory_audit,
    create_sku,
    get_sku,
    get_sku_stock,
    list_movements,
    list_skus,
    reject_direct_stock_edit,
)
from .telemetry import publish_event
import time

router = APIRouter(prefix="/inventory", tags=["inventory"])


def _emit_order_validation(event_type: str, *, warehouse=None, client_id=None,
                           product_id=None, product_category=None, quantity=None,
                           reason_code: str, field_group: str | None = None,
                           user_id: str | None = None) -> None:
    properties = {
        "warehouse": {"LA": "los_angeles", "ZGZ": "zaragoza"}.get(warehouse),
        "client_id": client_id,
        "product_id": str(product_id) if product_id is not None else None,
        "product_category": product_category if product_category in {"fashion", "electronics", "cosmetics"} else None,
        "quantity": quantity if isinstance(quantity, int) and not isinstance(quantity, bool) and quantity >= 0 else None,
        "reason_code": reason_code,
    }
    if field_group:
        properties["field_group"] = field_group
    try:
        publish_event(event_type, properties, user_id)
    except Exception:
        # Business validation must not depend on telemetry availability.
        pass


def _sku_response(session: Session, sku) -> dict:
    return {**sku.model_dump(), "current_stock": get_sku_stock(session, sku)}


@router.post("/clients", response_model=ClientResponse, status_code=201)
def post_client(payload: ClientCreate, session: Session = Depends(get_db),
                _current_user: dict = Depends(get_current_user)):
    try:
        return create_client(session, payload)
    except Exception as error:
        session.rollback()
        raise HTTPException(
            status_code=409, detail="Client ID or name already exists") from error


@router.get("/products", response_model=list[SKUResponse])
def get_products(session: Session = Depends(get_db)):
    return [_sku_response(session, sku) for sku, _stock in list_skus(session)]


@router.post("/products", response_model=SKUResponse, status_code=status.HTTP_201_CREATED)
def post_product(
    payload: SKUCreate,
    session: Session = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return _sku_response(session, create_sku(session, payload))


@router.get("/products/{sku_id}", response_model=SKUResponse)
def get_product(sku_id: int, warehouse: Warehouse | None = None,
                session: Session = Depends(get_db)):
    started = time.perf_counter()
    sku = get_sku(session, sku_id)
    if sku is None:
        if warehouse is not None:
            try:
                publish_event("product_sku_lookup_performed", {
                    "warehouse": "los_angeles" if warehouse == "LA" else "zaragoza",
                    "client_id": None, "product_id": None,
                    "product_category": None, "quantity": None,
                    "outcome": "not_found",
                    "duration_ms": int((time.perf_counter() - started) * 1000),
                })
            except Exception:
                pass
        raise HTTPException(status_code=404, detail="SKU not found")
    try:
        publish_event("product_sku_lookup_performed", {
            "warehouse": "los_angeles" if sku.warehouse == "LA" else "zaragoza",
            "client_id": sku.client_id,
            "product_id": str(sku.id),
            "product_category": str(sku.category),
            "quantity": get_sku_stock(session, sku),
            "outcome": "found",
            "duration_ms": int((time.perf_counter() - started) * 1000),
        })
    except Exception:
        pass
    return _sku_response(session, sku)


@router.post("/orders/inbound", response_model=StockEntryResponse, status_code=201)
def post_inbound(
    payload: StockEntryCreate,
    session: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    entry = create_entry(session, payload, str(current_user["id"]))
    if entry is None:
        _emit_order_validation(
            "inbound_order_validation_failed", warehouse=payload.warehouse,
            quantity=payload.quantity, reason_code="sku_not_found",
            field_group="product_reference", user_id=str(current_user["id"]),
        )
        raise HTTPException(
            status_code=404, detail="SKU not found for warehouse")
    return entry


@router.post("/orders/outbound", response_model=StockExitResponse, status_code=201)
def post_outbound(
    payload: StockExitCreate,
    session: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    stock_exit, available, sku = create_exit(
        session, payload, str(current_user["id"]))
    if sku is None or sku.warehouse != payload.warehouse:
        _emit_order_validation(
            "outbound_order_validation_failed", warehouse=payload.warehouse,
            quantity=payload.quantity, reason_code="sku_not_found",
            field_group="product_reference", user_id=str(current_user["id"]),
        )
        raise HTTPException(
            status_code=404, detail="SKU not found for warehouse")
    if stock_exit is None:
        _emit_order_validation(
            "outbound_order_validation_failed", warehouse=payload.warehouse,
            client_id=sku.client_id, product_id=sku.id,
            product_category=str(sku.category), quantity=payload.quantity,
            reason_code="insufficient_stock", field_group="quantity",
            user_id=str(current_user["id"]),
        )
        raise HTTPException(
            status_code=400,
            detail=(f"Insufficient stock for SKU '{sku.sku}'. Available: "
                    f"{available}, requested: {payload.quantity}."),
        )
    return stock_exit


@router.post("/stock/direct-edit", status_code=409)
def reject_stock_edit(
    sku_id: int,
    warehouse: Warehouse,
    quantity: int = Query(ge=0),
    session: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not reject_direct_stock_edit(
        session, sku_id, warehouse, quantity,
        current_user.get("role", "user") if current_user.get("role") in {
            "admin", "manager", "user"} else "user",
        str(current_user["id"]),
    ):
        raise HTTPException(
            status_code=404, detail="SKU not found for warehouse")
    raise HTTPException(
        status_code=409, detail="Stock changes require an inbound or outbound order")


@router.post("/audits", status_code=201)
def post_inventory_audit(
    payload: InventoryAuditCreate,
    session: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    audit = create_inventory_audit(session, payload, str(current_user["id"]))
    if audit is None:
        raise HTTPException(
            status_code=404, detail="SKU not found for warehouse")
    return audit


@router.get("/orders", response_model=list[StockMovementResponse])
def get_orders(session: Session = Depends(get_db)):
    movements = []
    for kind, sku, movement in list_movements(session):
        common = {"movement_type": kind, "sku": _sku_response(session, sku)}
        movements.append({**common, "entry": movement if kind == "entry" else None,
                          "exit": movement if kind == "exit" else None})
    return movements
