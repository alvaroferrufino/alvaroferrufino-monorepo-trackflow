"""Incident schema and validation vocabulary."""

from dataclasses import dataclass
from decimal import Decimal

COLUMNS = (
    "incident_id", "date", "country", "customer_type", "tracking_number",
    "carrier", "category", "description", "status", "customer_email",
    "satisfaction_score",
)
CUSTOMER_TYPES = ("B2B", "B2C")
CARRIERS_BY_COUNTRY = {
    "US": ("UPS", "FEDEX", "DHL_US"),
    "ES": ("MRW", "SEUR", "DHL_ES", "LOCAL_ES"),
}
CATEGORIES = (
    "LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE",
)
STATUSES = ("OPEN", "CLOSED", "DISCARDED")
ERROR_TYPES = (
    "invalid_tracking_number", "carrier_country_mismatch", "invalid_category",
    "invalid_email", "closed_without_score", "invalid_satisfaction_score",
    "invalid_country", "invalid_customer_type", "invalid_description",
    "invalid_incident_id", "invalid_date",
)


@dataclass(frozen=True)
class Incident:
    incident_id: str
    date: str
    country: str
    tracking_number: str
    carrier: str
    customer_type: str
    category: str
    status: str
    satisfaction_score: Decimal | None
    description: str


@dataclass(frozen=True)
class ParsedIncidents:
    incidents: list[Incident]
    invalid_rows: int
    errors: dict[str, int]
