"""Pydantic contracts for the supplier directory."""

from datetime import datetime, timezone
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Country(str, Enum):
    USA = "USA"
    SPAIN = "Spain"


class Currency(str, Enum):
    USD = "USD"
    EUR = "EUR"


class SupplierStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


SUPPLIER_CATEGORIES = frozenset({
    "carrier_last_mile", "carrier_international", "warehouse_supplies",
    "packaging_materials", "reverse_logistics", "fleet_maintenance",
    "it_and_wms_software", "cleaning_and_facilities",
})
PositiveRate = Annotated[float, Field(gt=0)]


class SupplierFields(BaseModel):
    model_config = ConfigDict(use_enum_values=True, extra="forbid")
    name: str = Field(min_length=1)
    country: Country
    categories: list[str] = Field(min_length=1)
    rate_per_shipment: PositiveRate
    currency: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    status: SupplierStatus = SupplierStatus.ACTIVE
    service_zone: str | None = None
    contact_email: str = Field(
        min_length=3, json_schema_extra={"format": "email"})
    address: str = Field(min_length=1)
    phone: str = Field(min_length=3)
    notes: str | None = None

    @field_validator("categories")
    @classmethod
    def valid_categories(cls, value: list[str]) -> list[str]:
        if any(item not in SUPPLIER_CATEGORIES for item in value):
            raise ValueError("category contains an unsupported value")
        return value


class SupplierCreate(SupplierFields):
    pass


class SupplierUpdate(SupplierFields):
    """Editable supplier fields; identity and timestamp remain server-owned."""


class Supplier(SupplierFields):
    id: int
    updated_at: datetime


class RateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rate_per_shipment: PositiveRate


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: SupplierStatus


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
