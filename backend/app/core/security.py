from datetime import datetime, timedelta, timezone
from enum import StrEnum
from uuid import UUID

import jwt

from app.core.config import get_settings


class UserRole(StrEnum):
    ADMINISTRADOR = "administrador"
    INSPECTOR = "inspector"
    POSTVENTA = "postventa"


def create_access_token(
    *,
    user_id: UUID,
    role: UserRole,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.jwt_access_token_expire_minutes)
    )
    claims = {
        "sub": str(user_id),
        "role": role.value,
        "type": "access",
        "iat": now,
        "exp": expires_at,
        "iss": settings.jwt_issuer,
    }
    return jwt.encode(
        claims,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> tuple[UUID, UserRole]:
    settings = get_settings()
    claims = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        issuer=settings.jwt_issuer,
        options={"require": ["exp", "iat", "iss", "role", "sub", "type"]},
    )
    if claims["type"] != "access":
        raise jwt.InvalidTokenError("Unsupported token type")
    try:
        user_id = UUID(claims["sub"])
        role = UserRole(claims["role"])
    except (TypeError, ValueError) as exc:
        raise jwt.InvalidTokenError("Invalid user identity or role") from exc
    return user_id, role
