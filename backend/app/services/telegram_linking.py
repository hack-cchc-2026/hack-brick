import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

# Sin caracteres ambiguos (0/O, 1/I) para que el código se pueda dictar o copiar sin errores.
CODIGO_ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODIGO_LONGITUD = 8
VIGENCIA_CODIGO = timedelta(hours=24)


def generate_linking_code() -> str:
    return "".join(secrets.choice(CODIGO_ALFABETO) for _ in range(CODIGO_LONGITUD))


def normalize_linking_code(code: str) -> str:
    return code.strip().upper()


def hash_linking_code(code: str, *, secret: str) -> str:
    """HMAC del código con el secreto de la aplicación como pepper.

    Rotar JWT_SECRET_KEY invalida los códigos pendientes; deben generarse de nuevo.
    """
    return hmac.new(
        secret.encode("utf-8"),
        normalize_linking_code(code).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def linking_expiry(now: datetime) -> datetime:
    return now + VIGENCIA_CODIGO


def is_linking_code_valid(expires_at: datetime | None, now: datetime) -> bool:
    return expires_at is not None and now < expires_at
