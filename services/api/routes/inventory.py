"""Authenticated inventory API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from ..auth import get_current_user
from ..database import get_db
from ..inventory_schemas import (
    SKUCreate,
    SKUResponse,
    StockEntryCreate,
    StockEntryResponse,
    StockExitCreate,
    StockExitResponse,
    StockMovementResponse,
)
from ..inventory_service import (
    create_entry,
    create_exit,
    create_sku,
    get_sku,
    get_sku_stock,
    list_movements,
    list_skus,
)

router = APIRouter(prefix="/inventory", tags=["inventory"])


def _sku_response(session: Session, sku) -> dict:
    return {**sku.model_dump(), "current_stock": get_sku_stock(session, sku)}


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
def get_product(sku_id: int, session: Session = Depends(get_db)):
    sku = get_sku(session, sku_id)
    if sku is None:
        raise HTTPException(status_code=404, detail="SKU not found")
    return _sku_response(session, sku)


@router.post("/orders/inbound", response_model=StockEntryResponse, status_code=201)
def post_inbound(
    payload: StockEntryCreate,
    session: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    entry = create_entry(session, payload, str(current_user["id"]))
    if entry is None:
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
        raise HTTPException(
            status_code=404, detail="SKU not found for warehouse")
    if stock_exit is None:
        raise HTTPException(
            status_code=400,
            detail=(f"Insufficient stock for SKU '{sku.sku}'. Available: "
                    f"{available}, requested: {payload.quantity}."),
        )
    return stock_exit


@router.get("/orders", response_model=list[StockMovementResponse])
def get_orders(session: Session = Depends(get_db)):
    movements = []
    for kind, sku, movement in list_movements(session):
        common = {"movement_type": kind, "sku": _sku_response(session, sku)}
        movements.append({**common, "entry": movement if kind == "entry" else None,
                          "exit": movement if kind == "exit" else None})
    return movements
