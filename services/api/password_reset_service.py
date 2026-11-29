"""Password-reset email delivery and token lifecycle services for AUTH-03."""

import hashlib
import html
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException
from passlib.hash import bcrypt
from tinydb import Query

from .auth_database import users_table
from .password_reset_database import (
    create_password_audit_event,
    create_reset_token_record,
    password_audit_table,
    reset_tokens_table,
    update_reset_token_record,
)


class ResendConfigurationError(RuntimeError):
    """Raised if required Resend settings are absent or invalid."""


def reset_token_ttl_minutes() -> int:
    raw = os.environ.get("TRACKFLOW_PASSWORD_RESET_TOKEN_TTL_MINUTES", "30")
    try:
        minutes = int(raw)
    except ValueError as error:
        raise ResendConfigurationError(
            "TRACKFLOW_PASSWORD_RESET_TOKEN_TTL_MINUTES must be an integer"
        ) from error
    if not 15 <= minutes <= 60:
        raise ResendConfigurationError(
            "TRACKFLOW_PASSWORD_RESET_TOKEN_TTL_MINUTES must be between 15 and 60"
        )
    return minutes


def reset_rate_limit_per_hour() -> int:
    raw = os.environ.get("TRACKFLOW_PASSWORD_RESET_RATE_LIMIT_PER_HOUR", "3")
    try:
        limit = int(raw)
    except ValueError as error:
        raise ResendConfigurationError(
            "TRACKFLOW_PASSWORD_RESET_RATE_LIMIT_PER_HOUR must be a positive integer"
        ) from error
    if limit < 1:
        raise ResendConfigurationError(
            "TRACKFLOW_PASSWORD_RESET_RATE_LIMIT_PER_HOUR must be a positive integer"
        )
    return limit


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def build_reset_email_html(reset_url: str, ttl_minutes: int) -> str:
    safe_url = html.escape(reset_url, quote=True)
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Restablecer contraseña de TrackFlow</title></head>
<body style="margin:0;background:#f3f4f6;font-family:Arial,Helvetica,sans-serif;color:#172033;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f3f4f6;padding:24px 12px;"><tr><td align="center">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;background:#ffffff;border-radius:14px;overflow:hidden;">
<tr><td style="padding:28px 24px;background:#172554;color:#ffffff;"><div style="font-size:22px;font-weight:700;">TrackFlow</div><div style="padding-top:8px;font-size:14px;color:#dbeafe;">Restablecimiento de contraseña</div></td></tr>
<tr><td style="padding:28px 24px;font-size:16px;line-height:1.6;"><h1 style="margin:0 0 16px;font-size:22px;line-height:1.3;">Elige una contraseña nueva</h1>
<p style="margin:0 0 20px;">Recibimos una solicitud para restablecer la contraseña de tu cuenta. Usa el botón de abajo para continuar.</p>
<p style="margin:26px 0;text-align:center;"><a href="{safe_url}" style="display:inline-block;padding:14px 22px;background:#2563eb;color:#ffffff;text-decoration:none;border-radius:8px;font-weight:700;">Restablecer contraseña</a></p>
<p style="margin:0 0 12px;">Este enlace caduca en <strong>{ttl_minutes} minutos</strong> y solo se puede usar una vez.</p>
<p style="margin:0;color:#475569;font-size:13px;">Si el botón no funciona, copia este enlace en el navegador:<br><a href="{safe_url}" style="color:#1d4ed8;word-break:break-all;">{safe_url}</a></p>
<p style="margin:20px 0 0;color:#64748b;font-size:13px;">Si no solicitaste este cambio, puedes ignorar este mensaje.</p></td></tr>
<tr><td style="padding:16px 24px;background:#f8fafc;color:#64748b;font-size:12px;">Este mensaje se envió automáticamente. No respondas a este correo.</td></tr>
</table></td></tr></table></body></html>"""


def send_reset_email(email: str, token: str, ttl_minutes: int) -> None:
    api_key = os.environ.get("TRACKFLOW_RESEND_API_KEY")
    sender = os.environ.get("TRACKFLOW_EMAIL_FROM")
    frontend_url = os.environ.get("TRACKFLOW_FRONTEND_BASE_URL")
    if not api_key or not sender or not frontend_url:
        raise ResendConfigurationError("Resend email settings are incomplete")
    if os.environ.get("TRACKFLOW_PASSWORD_RESET_EMAIL_PROVIDER", "resend").lower() != "resend":
        raise ResendConfigurationError(
            "Unsupported password-reset email provider")

    base_url = frontend_url.rstrip("/")
    query = urlencode({"token": token})
    reset_url = f"{base_url}/reset-password?{query}"
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}",
                 "Content-Type": "application/json"},
        json={
            "from": sender,
            "to": [email],
            "subject": "Restablece tu contraseña de TrackFlow",
            "html": build_reset_email_html(reset_url, ttl_minutes),
        },
        timeout=10.0,
    )
    response.raise_for_status()


def record_password_event(
    *, action: str, result: str, email: str | None, user_id: int | str | None,
    ip_address: str | None,
) -> None:
    create_password_audit_event(
        timestamp=utc_now().isoformat(), ip_address=ip_address, email=email,
        user_id=str(user_id) if user_id is not None else None,
        action=action, result=result,
    )


def request_password_reset(email: str, ip_address: str | None) -> None:
    normalized_email = email.strip().lower()
    now = utc_now()
    limit = reset_rate_limit_per_hour()
    one_hour_ago = (now - timedelta(hours=1)).isoformat()
    recent = password_audit_table().search(
        (Query().email == normalized_email)
        & (Query().action == "password_reset_requested")
        & (Query().timestamp >= one_hour_ago)
    )
    if len(recent) >= limit:
        record_password_event(
            action="password_reset_requested", result="rate_limited",
            email=normalized_email,
            user_id=recent[-1].get("user_id") if recent else None,
            ip_address=ip_address,
        )
        return

    # Count every request, including unknown emails, so the response and the
    # per-address limit do not reveal whether an account exists.
    attempt_event_id = create_password_audit_event(
        timestamp=now.isoformat(), ip_address=ip_address,
        email=normalized_email, user_id=None,
        action="password_reset_requested", result="accepted",
    )

    user = users_table().get(Query().email == normalized_email)
    if user is None or not user.get("is_active", False):
        password_audit_table().update(
            {"result": "not_sent"}, doc_ids=[attempt_event_id]
        )
        return

    try:
        ttl = reset_token_ttl_minutes()
        raw_token = secrets.token_urlsafe(32)
        created_at = now.isoformat()
        expires_at = (now + timedelta(minutes=ttl)).isoformat()
        digest = token_digest(raw_token)
        # Invalidate older active tokens before persisting the new one.
        previous = reset_tokens_table().search(
            (Query().user_id == str(user.doc_id)) & (Query().status == "active")
        )
        for item in previous:
            update_reset_token_record(item["token_hash"], {
                "status": "invalidated", "invalidated_at": created_at,
            })
        create_reset_token_record(
            token_hash=digest, user_id=str(user.doc_id), email=normalized_email,
            created_at=created_at, expires_at=expires_at,
        )
        send_reset_email(normalized_email, raw_token, ttl)
    except Exception:
        # Avoid revealing provider/configuration details via public response.
        password_audit_table().update(
            {"user_id": str(user.doc_id), "result": "delivery_failed"},
            doc_ids=[attempt_event_id],
        )
        record_password_event(
            action="password_reset_requested", result="delivery_failed",
            email=normalized_email, user_id=user.doc_id, ip_address=ip_address,
        )
        return
    password_audit_table().update(
        {"user_id": str(user.doc_id), "result": "sent"}, doc_ids=[attempt_event_id]
    )


def _valid_new_password(password: str) -> None:
    if len(password) < 8:
        raise HTTPException(
            status_code=422, detail="Password must be at least 8 characters")


def reset_password(token: str, new_password: str, ip_address: str | None) -> None:
    _valid_new_password(new_password)
    digest = token_digest(token)
    record = reset_tokens_table().get(Query().token_hash == digest)
    now = utc_now()
    if (
        record is None or record.get("status") != "active"
        or record.get("used_at") is not None or record.get("invalidated_at") is not None
    ):
        record_password_event(
            action="password_reset_completed", result="invalid_token",
            email=record.get("email") if record else None,
            user_id=record.get("user_id") if record else None, ip_address=ip_address,
        )
        raise HTTPException(
            status_code=400, detail="Invalid or expired reset token")
    try:
        expires_at = datetime.fromisoformat(record["expires_at"])
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
    except (KeyError, TypeError, ValueError):
        expires_at = now - timedelta(seconds=1)
    if expires_at <= now:
        update_reset_token_record(digest, {"status": "expired"})
        record_password_event(
            action="password_reset_completed", result="expired",
            email=record.get("email"), user_id=record.get("user_id"), ip_address=ip_address,
        )
        raise HTTPException(
            status_code=400, detail="Invalid or expired reset token")

    user = users_table().get(doc_id=int(record["user_id"]))
    if user is None or not user.get("is_active", False):
        update_reset_token_record(
            digest, {"status": "invalidated", "invalidated_at": now.isoformat()})
        record_password_event(
            action="password_reset_completed", result="invalid_user",
            email=record.get("email"), user_id=record.get("user_id"), ip_address=ip_address,
        )
        raise HTTPException(
            status_code=400, detail="Invalid or expired reset token")

    users_table().update({"hashed_password": bcrypt.hash(
        new_password)}, doc_ids=[user.doc_id])
    update_reset_token_record(digest, {
        "status": "used", "used_at": now.isoformat(),
    })
    record_password_event(
        action="password_reset_completed", result="success",
        email=user.get("email"), user_id=user.doc_id, ip_address=ip_address,
    )


def change_password(user: dict, current_password: str, new_password: str, ip_address: str | None) -> None:
    _valid_new_password(new_password)
    if not bcrypt.verify(current_password, user["hashed_password"]):
        record_password_event(
            action="password_changed", result="invalid_current_password",
            email=user.get("email"), user_id=user.get("id", user.doc_id), ip_address=ip_address,
        )
        raise HTTPException(
            status_code=400, detail="Current password is incorrect")
    users_table().update({"hashed_password": bcrypt.hash(
        new_password)}, doc_ids=[user.doc_id])
    record_password_event(
        action="password_changed", result="success",
        email=user.get("email"), user_id=user.get("id", user.doc_id), ip_address=ip_address,
    )
