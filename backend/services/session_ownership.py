from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from typing import Optional, Tuple
from urllib.parse import urlparse

from fastapi import HTTPException, Request, Response

_EPHEMERAL_DEV_SECRET: Optional[str] = None


def get_signing_secret() -> str:
    global _EPHEMERAL_DEV_SECRET
    secret = os.getenv("SESSION_SIGNING_SECRET", "").strip()
    if secret and secret != "replace_with_strong_random_secret_at_least_32_chars":
        return secret
    is_prod = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true" or os.getenv("ROAMORA_ENV", "").lower() == "production"
    if is_prod:
        raise RuntimeError("SESSION_SIGNING_SECRET must be configured in production.")
    if _EPHEMERAL_DEV_SECRET is None:
        _EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)
    return _EPHEMERAL_DEV_SECRET


def get_cookie_name() -> str:
    return os.getenv("SESSION_COOKIE_NAME", "roamora_owner")


def sign_owner_token(owner_id: str) -> str:
    secret = get_signing_secret().encode("utf-8")
    sig = hmac.new(secret, owner_id.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{owner_id}.{sig}"


def verify_owner_token(token: str) -> Optional[str]:
    if not token or "." not in token:
        return None
    owner_id, sig = token.rsplit(".", 1)
    if not owner_id or not sig:
        return None
    expected = hmac.new(get_signing_secret().encode("utf-8"), owner_id.encode("utf-8"), hashlib.sha256).hexdigest()
    if hmac.compare_digest(sig, expected):
        return owner_id
    return None


def verify_csrf_origin(request: Request) -> None:
    """Enforce same-origin check when Origin header is present on state-changing requests."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    origin = request.headers.get("origin")
    if not origin:
        return
    parsed = urlparse(origin)
    origin_host = parsed.netloc.lower()
    req_host = (request.headers.get("host") or "").lower()
    allowed_hosts = {req_host, "localhost:3000", "127.0.0.1:3000", "localhost:8000", "127.0.0.1:8000", "backend:8000"}
    for allowed_origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(","):
        cleaned = allowed_origin.strip()
        if cleaned and cleaned != "*":
            parsed_allowed = urlparse(cleaned)
            if parsed_allowed.netloc:
                allowed_hosts.add(parsed_allowed.netloc.lower())
    if origin_host not in allowed_hosts:
        raise HTTPException(status_code=403, detail="Cross-origin state-changing request rejected.")


def resolve_owner(request: Request) -> Tuple[str, bool]:
    """Return (owner_id, is_new). Rejects forged cookies safely by issuing a fresh owner."""
    raw = request.cookies.get(get_cookie_name())
    if raw:
        verified = verify_owner_token(raw)
        if verified:
            return verified, False
    return secrets.token_urlsafe(24), True


def attach_owner_cookie(response: Response, owner_id: str) -> None:
    secure = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    max_age = int(os.getenv("SESSION_COOKIE_MAX_AGE", "2592000"))
    response.set_cookie(
        key=get_cookie_name(),
        value=sign_owner_token(owner_id),
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
