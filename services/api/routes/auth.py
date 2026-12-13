"""Login and authenticated identity routes."""

from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, HTTPException, Request, status
from passlib.hash import bcrypt

from ..auth import create_access_token, get_current_user
from ..auth_models import (
    AuthMeResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
)
from ..auth_service import get_profile, get_user_by_email
from ..password_reset_service import (
    change_password,
    request_password_reset,
    reset_password,
)
from .telemetry import publish_event

router = APIRouter(prefix="/auth", tags=["auth"])
_LOGIN_FAILURE_TELEMETRY_WINDOW_SECONDS = 60
_last_login_failure_telemetry_at = 0.0
_login_failure_telemetry_lock = Lock()


def _publish_login_failure_telemetry() -> None:
    """Emit at most one coarse failure event per process-wide attempt window."""
    global _last_login_failure_telemetry_at
    with _login_failure_telemetry_lock:
        now = monotonic()
        if now - _last_login_failure_telemetry_at < _LOGIN_FAILURE_TELEMETRY_WINDOW_SECONDS:
            return
        try:
            publish_event("login_failed", {
                "auth_method": "password", "reason_code": "invalid_credentials",
                "outcome": "failure",
            })
        except Exception:
            return
        _last_login_failure_telemetry_at = now


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = get_user_by_email(payload.email)
    if user is None or not user.get("is_active", False) or not bcrypt.verify(payload.password, user["hashed_password"]):
        _publish_login_failure_telemetry()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    try:
        publish_event("login_succeeded", {
            "auth_method": "password", "outcome": "success",
            "actor_role": user.get("role") if user.get("role") in {"admin", "manager", "user"} else None,
        }, str(user.doc_id))
    except Exception:
        pass
    return {"access_token": create_access_token(user.doc_id), "token_type": "bearer"}


@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def forgot_password(payload: ForgotPasswordRequest, request: Request):
    request_password_reset(
        payload.email, request.client.host if request.client else None)
    return {"message": "Si la cuenta existe, recibirás un enlace para restablecer la contraseña."}


@router.post("/reset-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def reset_password_endpoint(payload: ResetPasswordRequest, request: Request):
    reset_password(
        payload.token, payload.new_password,
        request.client.host if request.client else None,
    )
    return {"message": "Password reset successfully"}


@router.post("/change-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def change_password_endpoint(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    change_password(
        current_user, payload.current_password, payload.new_password,
        request.client.host if request.client else None,
    )
    return {"message": "Password changed successfully"}


@router.get("/me", response_model=AuthMeResponse)
def read_me(current_user: dict = Depends(get_current_user)):
    return {"email": current_user["email"], "role": current_user["role"],
            "profile": get_profile(current_user.doc_id)}
