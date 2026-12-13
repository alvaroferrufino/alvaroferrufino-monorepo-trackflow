"""Authenticated self-service profile routes."""

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..auth_models import ProfilePublic, ProfileUpdate
from ..auth_service import get_profile, update_profile
from .telemetry import opaque_hash, publish_event

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfilePublic)
def read_my_profile(current_user: dict = Depends(get_current_user)):
    return get_profile(current_user.doc_id)


@router.put("/me", response_model=ProfilePublic)
def write_my_profile(payload: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    changes = payload.model_dump(exclude_unset=True)
    result = update_profile(current_user.doc_id, changes)
    field_groups = sorted({
        "name" if key in {"first_name", "last_name", "name"} else
        "contact" if key in {"phone", "email", "contact"} else
        "address" if key in {"address", "city", "postal_code", "country"} else
        "preferences"
        for key in changes
    })
    try:
        publish_event("user_profile_updated", {
            "user_id_hash": opaque_hash(str(current_user.doc_id)),
            "field_groups": field_groups,
            "actor_role": current_user.get("role", "user"),
        })
    except Exception:
        pass
    return result
