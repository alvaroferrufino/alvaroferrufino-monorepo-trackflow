"""Stateless JWT authentication dependencies and token utilities."""

import os
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from .auth_service import get_user_by_id

# Uvicorn may be launched from a workspace subdirectory; load the API-local
# settings independently of the shell's current working directory.
from .config import load_local_env

load_local_env()

ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def _secret_key() -> str:
    key = os.environ.get(
        "TRACKFLOW_SECRET_KEY") or os.environ.get("SECRET_KEY")
    if not key:
        raise RuntimeError("TRACKFLOW_SECRET_KEY must be set")
    return key


def _expiry_minutes() -> int:
    try:
        minutes = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    except ValueError as error:
        raise RuntimeError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be an integer") from error
    if minutes < 1:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
    return minutes


def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=_expiry_minutes())
    return jwt.encode({"sub": str(user_id), "exp": expires}, _secret_key(), algorithm=ALGORITHM)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, _secret_key(), algorithms=[ALGORITHM])
        subject = payload.get("sub")
        if not isinstance(subject, str) or not subject.isdigit():
            raise credentials_error
    except (JWTError, ValueError) as error:
        raise credentials_error from error
    user = get_user_by_id(int(subject))
    if user is None or not user.get("is_active", False):
        raise credentials_error
    return user


def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return current_user
