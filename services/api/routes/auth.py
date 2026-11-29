"""Login and authenticated identity routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from passlib.hash import bcrypt

from ..auth import create_access_token, get_current_user
from ..auth_models import AuthMeResponse, LoginRequest, TokenResponse
from ..auth_service import get_profile, get_user_by_email

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = get_user_by_email(payload.email)
    if user is None or not user.get("is_active", False) or not bcrypt.verify(payload.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_access_token(user.doc_id), "token_type": "bearer"}


@router.get("/me", response_model=AuthMeResponse)
def read_me(current_user: dict = Depends(get_current_user)):
    return {"email": current_user["email"], "role": current_user["role"],
            "profile": get_profile(current_user.doc_id)}
