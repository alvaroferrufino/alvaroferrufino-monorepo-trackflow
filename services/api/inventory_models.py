"""SQLModel ORM entities for warehouse inventory."""

from datetime import datetime, timezone

from sqlmodel import Field, Relationship, SQLModel


class Client(SQLModel, table=True):
    """Brand that owns inventory; ID is an opaque stable UUID string."""

    client_id: str = Field(primary_key=True)
    name: str = Field(index=True, unique=True)
    skus: list["SKU"] = Relationship(back_populates="client")


class SKU(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    sku: str = Field(index=True)
    client_name: str
    client_id: str = Field(foreign_key="client.client_id", index=True)
    category: str
    warehouse: str = Field(index=True)
    minimum_stock: int = Field(default=0)

    stock_entries: list["StockEntry"] = Relationship(back_populates="sku")
    stock_exits: list["StockExit"] = Relationship(back_populates="sku")
    client: Client = Relationship(back_populates="skus")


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


class InventoryAudit(SQLModel, table=True):
    """A completed physical count and its system-stock comparison."""

    id: int | None = Field(default=None, primary_key=True)
    audit_id: str = Field(index=True, unique=True)
    sku_id: int = Field(foreign_key="sku.id", index=True)
    warehouse: str = Field(index=True)
    counted_quantity: int
    system_quantity: int
    quantity_delta: int
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))
