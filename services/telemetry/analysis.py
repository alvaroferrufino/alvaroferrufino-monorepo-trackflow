"""Pure telemetry aggregations for the configured event store.

Callers provide an explicit UTC half-open interval. The SQL query always
constrains timestamps before Pandas receives rows; aggregations do not mutate
the database or infer default time windows.

An authentication failure-rate metric is intentionally not implemented:
the observed event store contains ``session_expired`` rather than
``user_login_failed`` / ``user_login_succeeded`` (the catalogue names are
``login_failed`` / ``login_succeeded``), so those login outcomes cannot be
assumed to exist in the selected data.
"""

from datetime import datetime
from typing import Any

import pandas as pd
from sqlalchemy import text
from services.api import database


_RANGE_QUERY = text(
    "SELECT timestamp, event_type, tags "
    "FROM public.telemetry_events "
    "WHERE timestamp >= :start AND timestamp < :end"
)
_TECHNICAL_EVENT_TYPES = (
    "login_failed",
    "login_succeeded",
    "access_denied",
    "api_request_slow",
    "api_request_failed",
    "api_validation_rejected",
    "backoffice_action_failed",
    "session_expired",
)


def _load_events(
    start_date: datetime,
    end_date: datetime,
    event_type: str | None = None,
    event_types: tuple[str, ...] | None = None,
) -> pd.DataFrame:
    """Load only events in the caller-provided interval."""
    if database.engine is None:
        raise RuntimeError("Telemetry analysis requires DATABASE_URL")
    query = _RANGE_QUERY
    params: dict[str, Any] = {"start": start_date, "end": end_date}
    if event_type is not None:
        query = text(
            "SELECT timestamp, event_type, tags "
            "FROM public.telemetry_events "
            "WHERE timestamp >= :start AND timestamp < :end "
            "AND event_type = :event_type"
        )
        params["event_type"] = event_type
    elif event_types:
        type_parameters = {f"event_type_{index}": value
                           for index, value in enumerate(event_types)}
        placeholders = ", ".join(f":{name}" for name in type_parameters)
        query = text(
            "SELECT timestamp, event_type, tags "
            "FROM public.telemetry_events "
            "WHERE timestamp >= :start AND timestamp < :end "
            f"AND event_type IN ({placeholders})"
        )
        params.update(type_parameters)
    with database.engine.connect() as connection:
        return pd.read_sql_query(
            query,
            connection,
            params=params,
        )


def _normalize_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    """Apply the common UTC timestamp and calendar-date refinement."""
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["date"] = df["timestamp"].dt.date
    return df


def events_per_day(start_date: datetime, end_date: datetime) -> list[dict[str, Any]]:
    """Return total stored telemetry events per UTC date in the interval."""
    df = _load_events(start_date, end_date)
    df = _normalize_timestamps(df)
    result = df.groupby("date", as_index=False).agg(
        event_count=("event_type", "count"))
    result["date"] = result["date"].astype(str)
    return result.reset_index(drop=True).to_dict(orient="records")


def technical_events_by_type(
    start_date: datetime, end_date: datetime
) -> list[dict[str, Any]]:
    """Return technical-event count and share by event type and UTC date.

    The technical set includes operational failures, access outcomes, and
    ``session_expired``. Counts are grouped by date/type; proportion is within
    the technical events on that date.
    """
    df = _load_events(start_date, end_date, event_types=_TECHNICAL_EVENT_TYPES)
    df = df.loc[df["event_type"].isin(_TECHNICAL_EVENT_TYPES)].copy()
    df = df.dropna(subset=["event_type"])
    df = _normalize_timestamps(df)
    df["is_technical"] = df["event_type"].isin(_TECHNICAL_EVENT_TYPES)
    result = df.groupby(["date", "event_type"], as_index=False).agg(
        event_count=("is_technical", "sum")
    )
    result["proportion"] = result["event_count"] / \
        result.groupby("date")["event_count"].transform("sum")
    result["date"] = result["date"].astype(str)
    return result.reset_index(drop=True).to_dict(orient="records")


def web_vitals_summary_by_metric(
    start_date: datetime, end_date: datetime
) -> list[dict[str, Any]]:
    """Summarize Web Vitals by UTC date, metric and technical route family."""
    df = _load_events(start_date, end_date, event_type="web_vital_measured")
    df = df.loc[df["event_type"].eq("web_vital_measured")].copy()
    tags = pd.json_normalize(df["tags"].tolist(), sep="_")
    df["metric"] = tags.get("metric")
    df["value"] = pd.to_numeric(tags.get("value"), errors="coerce")
    df["route_family"] = tags.get("route_family")
    df = df.dropna(subset=["metric", "value"])
    df = _normalize_timestamps(df)
    result = df.groupby(["date", "metric", "route_family"], as_index=False).agg(
        sample_count=("value", "count"),
        mean_value=("value", "mean"),
    )
    result["date"] = result["date"].astype(str)
    return result.reset_index(drop=True).to_dict(orient="records")
