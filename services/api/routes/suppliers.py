"""CRUD API for the persistent supplier directory."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from tinydb import Query as TinyQuery

from ..database import suppliers_table
from ..models import RateUpdate, StatusUpdate, Supplier, SupplierCreate
from ..auth import get_current_user

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


def _record(doc) -> dict:
    return {**doc, "id": doc.doc_id}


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
