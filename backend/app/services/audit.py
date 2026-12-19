from typing import Any
from uuid import UUID

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auditoria import AuditoriaAcceso

EVENTOS_ACCESO = frozenset(
    {
        "login_ok",
        "login_fallido",
        "evidencia_consultada",
        "acta_descargada",
        "telegram_vinculado",
        "telegram_desvinculado",
        "codigo_vinculacion_generado",
    }
)
# Nunca se guardan secretos ni datos personales en el detalle de un evento.
_CLAVES_PROHIBIDAS = frozenset({"password", "contrasena", "email", "token", "codigo", "codigo_vinculacion"})
_MAX_USER_AGENT = 512


class EventoNoPermitidoError(ValueError):
    pass


def client_info(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return ip, user_agent[:_MAX_USER_AGENT] if user_agent else None


def build_access_event(
    *,
    evento: str,
    usuario_id: UUID | None,
    ip: str | None,
    user_agent: str | None,
    detalle: dict[str, Any] | None = None,
) -> AuditoriaAcceso:
    if evento not in EVENTOS_ACCESO:
        raise EventoNoPermitidoError(f"Evento de acceso no reconocido: {evento}")
    payload = dict(detalle or {})
    prohibidas = _CLAVES_PROHIBIDAS.intersection(key.lower() for key in payload)
    if prohibidas:
        raise EventoNoPermitidoError(f"El detalle de auditoría no puede contener: {sorted(prohibidas)}")
    return AuditoriaAcceso(
        evento=evento,
        usuario_id=usuario_id,
        ip=ip,
        user_agent=user_agent[:_MAX_USER_AGENT] if user_agent else None,
        detalle=payload,
    )


def registrar_acceso(
    session: AsyncSession,
    *,
    evento: str,
    usuario_id: UUID | None,
    ip: str | None,
    user_agent: str | None,
    detalle: dict[str, Any] | None = None,
) -> None:
    """Agrega el evento a la sesión. Quien llama debe hacer commit."""
    session.add(
        build_access_event(
            evento=evento,
            usuario_id=usuario_id,
            ip=ip,
            user_agent=user_agent,
            detalle=detalle,
        )
    )
