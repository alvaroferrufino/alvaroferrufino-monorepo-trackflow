"""User CRUD routes."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from tinydb import Query

from ..auth import get_current_user, require_admin
from ..auth_database import profiles_table, users_table
from ..auth_models import UserCreate, UserPublic, UserRegistered, UserUpdate, UserRole
from ..auth_service import create_user, delete_user, get_user_by_id, update_user, _public_user

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserRegistered, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserCreate):
    return create_user(payload.email, payload.password, UserRole.USER,
                       payload.name, payload.phone, payload.address)


@router.get("", response_model=list[UserPublic])
def list_users(_admin: dict = Depends(require_admin)):
    return [_public_user(user) for user in users_table().all()]


@router.get("/{user_id}", response_model=UserPublic)
def get_user(user_id: int, current_user: dict = Depends(get_current_user)):
    if current_user.doc_id != user_id and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Cannot access another user's account")
    user = get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return _public_user(user)


@router.put("/{user_id}", response_model=UserPublic)
def put_user(user_id: int, payload: UserUpdate, current_user: dict = Depends(get_current_user)):
    is_admin = current_user.get("role") == "admin"
    if current_user.doc_id != user_id and not is_admin:
        raise HTTPException(
            status_code=403, detail="Cannot modify another user's account")
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not is_admin and ("email" in changes or "role" in changes):
        raise HTTPException(
            status_code=403, detail="Only admins can change email or role")
    return update_user(user_id, changes)


@router.delete("/{user_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
def remove_user(user_id: int, current_user: dict = Depends(get_current_user)):
    if current_user.doc_id != user_id and current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="Cannot delete another user's account")
    delete_user(user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
