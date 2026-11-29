"""Read and validate TrackFlow incident CSV files."""

import csv
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .schema import (
    CATEGORIES, CARRIERS_BY_COUNTRY, COLUMNS, CUSTOMER_TYPES, ERROR_TYPES,
    STATUSES, Incident, ParsedIncidents,
)

INCIDENT_ID_PATTERN = re.compile(r"TRF-\d{6}")
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_incidents(path: str | Path) -> ParsedIncidents:
    incidents = []
    errors = dict.fromkeys(ERROR_TYPES, 0)
    invalid_rows = 0
    with open(path, encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file, strict=True)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError(
                "La cabecera CSV debe contener exactamente las columnas esperadas en orden")
        for line_number, row in enumerate(reader, start=2):
            values = {
                key: value.strip() if value is not None else ""
                for key, value in row.items() if key is not None
            }
            row_errors = set()
            # DictReader stores extra fields under key None. Treat the record as
            # invalid, but still validate the expected columns and aggregate rules.
            if None in row:
                row_errors.add("invalid_description")
            if not INCIDENT_ID_PATTERN.fullmatch(values["incident_id"]):
                row_errors.add("invalid_incident_id")
            if not DATE_PATTERN.fullmatch(values["date"]):
                row_errors.add("invalid_date")
            else:
                try:
                    from datetime import date
                    date.fromisoformat(values["date"])
                except ValueError:
                    row_errors.add("invalid_date")
            if values["country"] not in CARRIERS_BY_COUNTRY:
                row_errors.add("invalid_country")
            if values["customer_type"] not in CUSTOMER_TYPES:
                row_errors.add("invalid_customer_type")
            if len(values["tracking_number"]) < 8:
                row_errors.add("invalid_tracking_number")
            if values["carrier"] not in CARRIERS_BY_COUNTRY.get(values["country"], ()):
                row_errors.add("carrier_country_mismatch")
            if values["category"] not in CATEGORIES:
                row_errors.add("invalid_category")
            if len(values["description"]) < 5:
                row_errors.add("invalid_description")
            if values["status"] not in STATUSES:
                row_errors.add("invalid_status")
            if "@" not in values["customer_email"]:
                row_errors.add("invalid_email")
            score = None
            if values["satisfaction_score"]:
                try:
                    score = Decimal(values["satisfaction_score"])
                    if (not score.is_finite() or score != score.to_integral_value()
                            or not Decimal(1) <= score <= Decimal(5)):
                        raise InvalidOperation
                except InvalidOperation:
                    row_errors.add("invalid_satisfaction_score")
            elif values["status"] == "CLOSED":
                row_errors.add("closed_without_score")
            if row_errors:
                invalid_rows += 1
                for error in row_errors:
                    errors[error] = errors.get(error, 0) + 1
                continue
            incidents.append(Incident(
                incident_id=values["incident_id"], date=values["date"],
                country=values["country"], tracking_number=values["tracking_number"],
                carrier=values["carrier"],
                customer_type=values["customer_type"], category=values["category"],
                status=values["status"], satisfaction_score=score,
                description=values["description"],
            ))
    return ParsedIncidents(incidents=incidents, invalid_rows=invalid_rows, errors=errors)
