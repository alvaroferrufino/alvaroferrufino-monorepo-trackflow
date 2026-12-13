"""CRUD API for the persistent supplier directory."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from tinydb import Query as TinyQuery

from ..database import suppliers_table
from ..models import RateUpdate, StatusUpdate, Supplier, SupplierCreate, SupplierUpdate
from ..auth import get_current_user
from .telemetry import publish_event

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


def _record(doc) -> dict:
    # Supply valid response fields for legacy TinyDB entries without opening a
    # second TinyDB handle while the list endpoint is reading the table.
    values = {"service_zone": None, "contact_email": "pendiente@example.invalid",
              "address": "Pendiente de completar", "phone": "Pendiente de completar", "notes": None}
    values.update(doc)
    for key in ("contact_email", "address", "phone"):
        if not values.get(key):
            values[key] = "pendiente@example.invalid" if key == "contact_email" else "Pendiente de completar"
    return {**values, "id": doc.doc_id}


def _find(supplier_id: int):
    item = suppliers_table().get(doc_id=supplier_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return item


@router.post("", response_model=Supplier, status_code=201)
def create_supplier(payload: SupplierCreate, _current_user: dict = Depends(get_current_user)):
    table = suppliers_table()
    data = payload.model_dump(mode="json")
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    doc_id = table.insert(data)
    try:
        category = payload.categories[0]
        publish_event("supplier_record_created", {
            "supplier_id": str(doc_id),
            "country": payload.country,
            "category": category if category in {"carrier_last_mile", "carrier_international", "warehouse_supplies", "packaging_materials", "reverse_logistics", "fleet_maintenance", "it_and_wms_software", "cleaning_and_facilities"} else "other",
            "status": payload.status,
        })
    except Exception:
        # Keep the supplier write independent of optional telemetry delivery.
        pass
    return _record(table.get(doc_id=doc_id))


@router.get("", response_model=list[Supplier])
def list_suppliers(country: str | None = None, category: str | None = None):
    table = suppliers_table()
    query = TinyQuery()
    predicate = None
    if country:
        predicate = query.country == country
    if category:
        part = query.categories.any([category])
        predicate = part if predicate is None else predicate & part
    records = table.search(predicate) if predicate is not None else table.all()
    return [_record(item) for item in records]


@router.get("/{supplier_id}", response_model=Supplier)
def get_supplier(supplier_id: int):
    return _record(_find(supplier_id))


@router.patch("/{supplier_id}/rate", response_model=Supplier)
def update_rate(supplier_id: int, payload: RateUpdate, _current_user: dict = Depends(get_current_user)):
    table = suppliers_table()
    _find(supplier_id)
    table.update({"rate_per_shipment": payload.rate_per_shipment, "updated_at": datetime.now(
        timezone.utc).isoformat()}, doc_ids=[supplier_id])
    return _record(_find(supplier_id))


@router.put("/{supplier_id}", response_model=Supplier)
def update_supplier(supplier_id: int, payload: SupplierUpdate,
                    _current_user: dict = Depends(get_current_user)):
    table = suppliers_table()
    _find(supplier_id)
    data = payload.model_dump(mode="json")
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    table.update(data, doc_ids=[supplier_id])
    return _record(_find(supplier_id))


@router.patch("/{supplier_id}/status", response_model=Supplier)
def update_status(supplier_id: int, payload: StatusUpdate, _current_user: dict = Depends(get_current_user)):
    table = suppliers_table()
    _find(supplier_id)
    table.update({"status": payload.status.value, "updated_at": datetime.now(
        timezone.utc).isoformat()}, doc_ids=[supplier_id])
    return _record(_find(supplier_id))


@router.delete("/{supplier_id}", response_model=None, status_code=204)
def delete_supplier(supplier_id: int, _current_user: dict = Depends(get_current_user)):
    _find(supplier_id)
    suppliers_table().remove(doc_ids=[supplier_id])
