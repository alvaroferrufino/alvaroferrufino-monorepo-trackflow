"""Inventory business logic backed by SQLModel sessions."""

from sqlalchemy import func
from sqlmodel import Session, select

from .inventory_models import SKU, StockEntry, StockExit
from .inventory_schemas import SKUCreate, StockEntryCreate, StockExitCreate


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
    sku = SKU(**payload.model_dump())
    session.add(sku)
    session.commit()
    session.refresh(sku)
    return sku


def get_sku(session: Session, sku_id: int) -> SKU | None:
    return session.get(SKU, sku_id)


def create_entry(
    session: Session, payload: StockEntryCreate, user_uuid: str
) -> StockEntry | None:
    sku = session.get(SKU, payload.sku_id)
    if sku is None or sku.warehouse != payload.warehouse:
        return None
    entry = StockEntry(**payload.model_dump(), user_uuid=user_uuid)
    session.add(entry)
    session.commit()
    session.refresh(entry)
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
    return stock_exit, available, sku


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
