"""Authenticated CRUD endpoints for candidate records and notes."""

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from tinydb import Query as TinyQuery

from ..auth import get_current_user
from ..records_database import records_table
from ..response_cache import TTLCache

router = APIRouter(prefix="/records",
                   tags=["records"], dependencies=[Depends(get_current_user)])
records_cache = TTLCache(ttl_seconds=15)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class RecordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    phone: str = Field(min_length=1)
    position: str = Field(min_length=1)
    experience_years: float = Field(ge=0, le=50)
    phone_country: str | None = None
    linkedin_url: str | None = None
    cv_url: str | None = None
    cv_file: dict[str, Any] | None = None
    country: str | None = None
    location: str | None = None
    work_authorization: str | None = None
    availability: int | None = None
    availability_details: str | None = None
    expected_salary: float | None = None
    recruitment_source: str | None = None
    relevant_urls: list[str] = Field(default_factory=list)
    additional_files: list[dict[str, Any]] = Field(default_factory=list)


class RecordCreateInput(RecordInput):
    # Legacy clients may send lifecycle values; create always normalizes them.
    status: str | None = None
    stage: str | None = None


class RecordPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str | None = None
    stage: str | None = None


class RecordResponse(BaseModel):
    id: str
    full_name: str
    email: str
    phone: str
    position: str
    experience_years: float
    phone_country: str | None = None
    linkedin_url: str | None = None
    cv_url: str | None = None
    cv_file: "RecordFileResponse | None" = None
    country: str | None = None
    location: str | None = None
    work_authorization: str | None = None
    availability: int | None = None
    availability_details: str | None = None
    expected_salary: float | None = None
    recruitment_source: str | None = None
    relevant_urls: list[str] = Field(default_factory=list)
    additional_files: list["RecordFileResponse"] = Field(default_factory=list)
    status: str
    stage: str
    created_at: str
    notes: list["NoteResponse"] = Field(default_factory=list)

    model_config = ConfigDict(extra="ignore")


class NoteResponse(BaseModel):
    id: str
    author: str
    content: str
    created_at: str


class RecordFileResponse(BaseModel):
    name: str
    type: str | None = None
    size: int | None = None
    content_base64: str | None = None


class RecordListResponse(BaseModel):
    data: list[RecordResponse]
    total: int


class NoteInput(BaseModel):
    author: str = Field(min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=2000)


def clean(document: Any) -> dict[str, Any]:
    result = dict(document)
    if result.get("status") == "new":
        result["status"] = "received"
    if result.get("stage") == "new":
        result["stage"] = "pending"
    return result


def find_record(record_id: str):
    table = records_table()
    item = table.get(TinyQuery().id == record_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return table, item


@router.get("", response_model=RecordListResponse)
def list_records(page: int = Query(1, ge=1), limit: int = Query(100, ge=1, le=100),
                 status: str | None = None, stage: str | None = None,
                 current_user: dict = Depends(get_current_user)):
    user_id = current_user.doc_id if hasattr(
        current_user, "doc_id") else current_user["id"]
    key = (user_id, page, limit, status, stage)

    def load_records():
        items = [clean(item) for item in records_table().all()]
        if status:
            items = [item for item in items if item.get("status") == status]
        if stage:
            items = [item for item in items if item.get("stage") == stage]
        items.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        total = len(items)
        start = (page - 1) * limit
        return {"data": items[start:start + limit], "total": total}

    result, _hit = records_cache.get_or_set(key, load_records)
    return result


@router.post("", response_model=RecordResponse, status_code=201)
def create_record(payload: RecordCreateInput):
    table = records_table()
    data = payload.model_dump()
    data.update({"status": data.get("status") or "received", "stage": data.get("stage") or "pending",
                 "created_at": now_iso(), "notes": []})
    record_id = str(uuid4())
    table.insert({**data, "id": record_id})
    records_cache.invalidate()
    return clean({**data, "id": record_id})


@router.get("/{record_id}", response_model=RecordResponse)
def get_record(record_id: str):
    _, item = find_record(record_id)
    return clean(item)


@router.put("/{record_id}", response_model=RecordResponse)
def replace_record(record_id: str, payload: RecordInput):
    table, item = find_record(record_id)
    data = payload.model_dump()
    item_data = clean(item)
    for key in ("status", "stage", "created_at", "notes"):
        if key in item:
            data[key] = item_data[key]
    data["id"] = record_id
    table.update(data, doc_ids=[item.doc_id])
    records_cache.invalidate()
    return clean(data)


@router.patch("/{record_id}", response_model=RecordResponse)
def patch_record(record_id: str, payload: RecordPatch):
    table, item = find_record(record_id)
    changes = payload.model_dump(exclude_unset=True)
    if "status" not in changes and "stage" not in changes:
        raise HTTPException(
            status_code=422, detail="No supported fields to update")
    updated = {**clean(item), **changes, "id": record_id}
    table.update(
        {**changes, **{"status": updated["status"], "stage": updated["stage"]}}, doc_ids=[item.doc_id])
    records_cache.invalidate()
    return updated


@router.get("/{record_id}/notes", response_model=list[NoteResponse])
def list_notes(record_id: str):
    _, item = find_record(record_id)
    return item.get("notes", [])


@router.post("/{record_id}/notes", response_model=NoteResponse, status_code=201)
def create_note(record_id: str, payload: NoteInput):
    table, item = find_record(record_id)
    note = {"id": str(uuid4()), **payload.model_dump(),
            "created_at": now_iso()}
    table.update(
        {"notes": [*item.get("notes", []), note]}, doc_ids=[item.doc_id])
    records_cache.invalidate()
    return note


@router.delete("/{record_id}/notes/{note_id}", response_model=None, status_code=204)
def delete_note(record_id: str, note_id: str):
    table, item = find_record(record_id)
    notes = item.get("notes", [])
    updated = [note for note in notes if str(note.get("id")) != note_id]
    if len(updated) == len(notes):
        raise HTTPException(status_code=404, detail="Note not found")
    table.update({"notes": updated}, doc_ids=[item.doc_id])
    records_cache.invalidate()
