"""Authenticated self-service profile routes."""

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..auth_models import ProfilePublic, ProfileUpdate
from ..auth_service import get_profile, update_profile

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfilePublic)
def read_my_profile(current_user: dict = Depends(get_current_user)):
    return get_profile(current_user.doc_id)


@router.put("/me", response_model=ProfilePublic)
def write_my_profile(payload: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    return update_profile(current_user.doc_id, payload.model_dump(exclude_unset=True))
