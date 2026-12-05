"""SQLModel ORM entities for warehouse inventory."""

from datetime import datetime, timezone

from sqlmodel import Field, Relationship, SQLModel


class SKU(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    sku: str = Field(index=True)
    client_name: str
    category: str
    warehouse: str = Field(index=True)

    stock_entries: list["StockEntry"] = Relationship(back_populates="sku")
    stock_exits: list["StockExit"] = Relationship(back_populates="sku")


class StockEntry(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    sku_id: int = Field(foreign_key="sku.id", index=True)
    quantity: int
    reference: str
    warehouse: str = Field(index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))
    user_uuid: str

    sku: SKU | None = Relationship(back_populates="stock_entries")


class StockExit(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    sku_id: int = Field(foreign_key="sku.id", index=True)
    quantity: int
    exit_type: str
    tracking_number: str | None = None
    warehouse: str = Field(index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))
    user_uuid: str

    sku: SKU | None = Relationship(back_populates="stock_exits")
