"""Pydantic request and response schemas for warehouse inventory."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

Warehouse = Literal["LA", "ZGZ"]
Category = Literal["fashion", "electronics", "cosmetics"]
ExitType = Literal["dispatch", "loss"]


class SKUCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    sku: str = Field(min_length=1)
    client_name: str = Field(min_length=1)
    client_id: UUID
    category: Category
    warehouse: Warehouse
    minimum_stock: int = Field(default=0, ge=0)


class SKUResponse(SKUCreate):
    id: int
    current_stock: int


class StockEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_id: int
    quantity: int = Field(gt=0)
    reference: str = Field(min_length=1)
    warehouse: Warehouse


class StockEntryResponse(BaseModel):
    id: int
    sku_id: int
    quantity: int
    reference: str
    warehouse: Warehouse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    user_uuid: str | None = None


class StockExitCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_id: int
    quantity: int = Field(gt=0)
    exit_type: ExitType
    tracking_number: str | None = None
    warehouse: Warehouse

    @model_validator(mode="after")
    def validate_tracking_number(self):
        if self.exit_type == "dispatch" and not self.tracking_number:
            raise ValueError("tracking_number is required for dispatch")
        if self.exit_type == "loss" and self.tracking_number is not None:
            raise ValueError("tracking_number must be null for loss")
        return self


class InventoryAuditCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_id: int
    warehouse: Warehouse
    counted_quantity: int = Field(ge=0)
    audit_id: str = Field(min_length=1)


class ClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: UUID
    name: str = Field(min_length=1, max_length=160)


class ClientResponse(BaseModel):
    client_id: UUID
    name: str

    model_config = ConfigDict(from_attributes=True)


class StockExitResponse(BaseModel):
    id: int
    sku_id: int
    quantity: int
    exit_type: ExitType
    tracking_number: str | None
    warehouse: Warehouse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    user_uuid: str | None = None


class SKUInMovementResponse(BaseModel):
    id: int
    name: str
    sku: str
    category: Category
    warehouse: Warehouse
    current_stock: int


class StockEntryInMovementResponse(BaseModel):
    id: int
    quantity: int
    reference: str
    warehouse: Warehouse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockExitInMovementResponse(BaseModel):
    id: int
    quantity: int
    exit_type: ExitType
    tracking_number: str | None
    warehouse: Warehouse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockMovementResponse(BaseModel):
    movement_type: Literal["entry", "exit"]
    sku: SKUInMovementResponse
    entry: StockEntryInMovementResponse | None = None
    exit: StockExitInMovementResponse | None = None

    @model_validator(mode="after")
    def match_movement_relation(self):
        if self.movement_type == "entry" and (self.entry is None or self.exit is not None):
            raise ValueError("entry movement must contain only entry")
        if self.movement_type == "exit" and (self.exit is None or self.entry is not None):
            raise ValueError("exit movement must contain only exit")
        return self
