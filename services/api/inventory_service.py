"""Inventory business logic backed by SQLModel sessions."""

from sqlalchemy import func
from sqlmodel import Session, select

from uuid import uuid4

from .inventory_models import Client, InventoryAudit, SKU, StockEntry, StockExit
from .inventory_schemas import ClientCreate, InventoryAuditCreate, SKUCreate, StockEntryCreate, StockExitCreate


def _publish(event_type: str, properties: dict, user_uuid: str) -> None:
    """Publish only schema-approved inventory dimensions to the intake logger."""
    from .routes.telemetry import publish_event

    try:
        publish_event(event_type, properties, user_uuid)
    except Exception:
        # Telemetry must not roll back or misreport a committed inventory action.
        import logging

        logging.getLogger(__name__).exception(
            "Inventory telemetry publication failed")


def _inventory_properties(sku: SKU, quantity: int) -> dict:
    return {
        "warehouse": "los_angeles" if sku.warehouse == "LA" else "zaragoza",
        "client_id": sku.client_id,
        "product_id": str(sku.id),
        "product_category": sku.category,
        "quantity": quantity,
    }


def get_sku_stock(session: Session, sku: SKU) -> int:
    """Calculate stock for this SKU and its warehouse from its movements."""
    entries = session.exec(
        select(func.coalesce(func.sum(StockEntry.quantity), 0)).where(
            StockEntry.sku_id == sku.id,
            StockEntry.warehouse == sku.warehouse,
        )
    ).one()
    exits = session.exec(
        select(func.coalesce(func.sum(StockExit.quantity), 0)).where(
            StockExit.sku_id == sku.id,
            StockExit.warehouse == sku.warehouse,
        )
    ).one()
    return int(entries - exits)


def list_skus(session: Session) -> list[tuple[SKU, int]]:
    return [(sku, get_sku_stock(session, sku)) for sku in session.exec(select(SKU)).all()]


def create_sku(session: Session, payload: SKUCreate) -> SKU:
    values = payload.model_dump()
    values["client_id"] = str(values["client_id"])
    client = session.get(Client, values["client_id"])
    if client is None:
        client = Client(
            client_id=values["client_id"], name=values["client_name"])
        session.add(client)
        session.flush()
    elif client.name != values["client_name"]:
        raise ValueError("client_name does not match the registered client_id")
    sku = SKU(**values)
    session.add(sku)
    session.commit()
    session.refresh(sku)
    return sku


def create_client(session: Session, payload: ClientCreate) -> Client:
    client = Client(client_id=str(payload.client_id),
                    name=payload.name.strip())
    session.add(client)
    session.commit()
    session.refresh(client)
    return client


def get_sku(session: Session, sku_id: int) -> SKU | None:
    return session.get(SKU, sku_id)


def create_entry(
    session: Session, payload: StockEntryCreate, user_uuid: str
) -> StockEntry | None:
    sku = session.get(SKU, payload.sku_id)
    if sku is None or sku.warehouse != payload.warehouse:
        return None
    previous_stock = get_sku_stock(session, sku)
    entry = StockEntry(**payload.model_dump(), user_uuid=user_uuid)
    session.add(entry)
    session.commit()
    session.refresh(entry)
    _publish("inbound_order_created", {
        **_inventory_properties(sku, entry.quantity), "order_id": str(entry.id),
    }, user_uuid)
    current_stock = get_sku_stock(session, sku)
    if sku.minimum_stock > 0 and previous_stock >= sku.minimum_stock and current_stock < sku.minimum_stock:
        _publish("stock_threshold_triggered", {
            **_inventory_properties(sku, current_stock),
            "threshold": sku.minimum_stock,
        }, user_uuid)
    return entry


def create_exit(
    session: Session, payload: StockExitCreate, user_uuid: str
) -> tuple[StockExit | None, int | None, SKU | None]:
    sku = session.get(SKU, payload.sku_id)
    if sku is None or sku.warehouse != payload.warehouse:
        return None, None, sku
    available = get_sku_stock(session, sku)
    if payload.quantity > available:
        return None, available, sku
    stock_exit = StockExit(**payload.model_dump(), user_uuid=user_uuid)
    session.add(stock_exit)
    session.commit()
    session.refresh(stock_exit)
    _publish("outbound_order_created", {
        **_inventory_properties(sku, stock_exit.quantity), "order_id": str(stock_exit.id),
    }, user_uuid)
    current_stock = get_sku_stock(session, sku)
    if sku.minimum_stock > 0 and available >= sku.minimum_stock and current_stock < sku.minimum_stock:
        _publish("stock_threshold_triggered", {
            **_inventory_properties(sku, current_stock),
            "threshold": sku.minimum_stock,
        }, user_uuid)
    return stock_exit, available, sku


def create_inventory_audit(session: Session, payload: InventoryAuditCreate,
                           user_uuid: str) -> InventoryAudit | None:
    sku = session.get(SKU, payload.sku_id)
    if sku is None or sku.warehouse != payload.warehouse:
        return None
    system_quantity = get_sku_stock(session, sku)
    audit = InventoryAudit(
        audit_id=payload.audit_id, sku_id=sku.id, warehouse=sku.warehouse,
        counted_quantity=payload.counted_quantity, system_quantity=system_quantity,
        quantity_delta=payload.counted_quantity - system_quantity,
    )
    session.add(audit)
    session.commit()
    session.refresh(audit)
    if audit.quantity_delta:
        _publish("inventory_discrepancy_detected", {
            **_inventory_properties(sku, audit.counted_quantity),
            "system_quantity": audit.system_quantity,
            "quantity_delta": audit.quantity_delta,
            "audit_id": audit.audit_id,
        }, user_uuid)
    return audit


def reject_direct_stock_edit(session: Session, sku_id: int, warehouse: str,
                             quantity: int, actor_role: str, user_uuid: str) -> bool:
    sku = session.get(SKU, sku_id)
    if sku is None or sku.warehouse != warehouse:
        return False
    _publish("direct_stock_edit_rejected", {
        **_inventory_properties(sku, quantity), "actor_role": actor_role,
        "reason_code": "direct_edit_not_supported",
    }, user_uuid)
    return True


def list_movements(session: Session) -> list[tuple[str, SKU, StockEntry | StockExit]]:
    result: list[tuple[str, SKU, StockEntry | StockExit]] = []
    for entry in session.exec(select(StockEntry)).all():
        sku = session.get(SKU, entry.sku_id)
        if sku is not None:
            result.append(("entry", sku, entry))
    for stock_exit in session.exec(select(StockExit)).all():
        sku = session.get(SKU, stock_exit.sku_id)
        if sku is not None:
            result.append(("exit", sku, stock_exit))
    return sorted(result, key=lambda item: item[2].created_at, reverse=True)
