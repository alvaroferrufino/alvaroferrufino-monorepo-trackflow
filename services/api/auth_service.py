"""User and profile business operations, persisted only in TinyDB."""

from datetime import datetime, timezone

from fastapi import HTTPException
from passlib.hash import bcrypt
from tinydb import Query

from .auth_database import profiles_table, users_table
from .auth_models import UserRole


def _public_user(document) -> dict:
    return {key: value for key, value in document.items() if key != "hashed_password"} | {"id": document.doc_id}


def get_user_by_id(user_id: int):
    return users_table().get(doc_id=user_id)


def get_user_by_email(email: str):
    return users_table().get(Query().email == email.lower())


def create_user(email: str, password: str, role: UserRole = UserRole.USER,
                name: str | None = None, phone: str | None = None,
                address: str | None = None) -> dict:
    table = users_table()
    normalized_email = email.lower()
    if table.contains(Query().email == normalized_email):
        raise HTTPException(status_code=409, detail="Email already registered")
    user_id = table.insert({
        "email": normalized_email,
        "hashed_password": bcrypt.hash(password),
        "is_active": True,
        "role": role.value if isinstance(role, UserRole) else role,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    table.update({"id": user_id}, doc_ids=[user_id])
    profile_id = profiles_table().insert(
        {"user_id": user_id, "name": name, "phone": phone, "address": address})
    profiles_table().update({"id": profile_id}, doc_ids=[profile_id])
    return _public_user(table.get(doc_id=user_id))


def update_user(user_id: int, changes: dict) -> dict:
    table = users_table()
    user = get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if "email" in changes:
        email = changes["email"].lower()
        existing = get_user_by_email(email)
        if existing is not None and existing.doc_id != user_id:
            raise HTTPException(
                status_code=409, detail="Email already registered")
        changes["email"] = email
    if "password" in changes:
        changes["hashed_password"] = bcrypt.hash(changes.pop("password"))
    role = changes.get("role")
    if isinstance(role, UserRole):
        changes["role"] = role.value
    profile_changes = {key: changes.pop(key) for key in (
        "name", "phone", "address") if key in changes}
    if changes:
        table.update(changes, doc_ids=[user_id])
    if profile_changes:
        profile = profiles_table().get(Query().user_id == user_id)
        if profile:
            profiles_table().update(profile_changes, doc_ids=[profile.doc_id])
    return _public_user(get_user_by_id(user_id))


def delete_user(user_id: int) -> None:
    user = get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    profiles = profiles_table()
    profile = profiles.get(Query().user_id == user_id)
    if profile:
        profiles.remove(doc_ids=[profile.doc_id])
    users_table().remove(doc_ids=[user_id])


def get_profile(user_id: int) -> dict:
    profile = profiles_table().get(Query().user_id == user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return {**profile, "id": profile.doc_id}


def update_profile(user_id: int, changes: dict) -> dict:
    profile = get_profile(user_id)
    profiles_table().update(changes, doc_ids=[profile["id"]])
    return get_profile(user_id)
