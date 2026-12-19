from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select

from app.core.config import get_settings
from app.core.dependencies import AuthenticatedUser, require_roles
from app.core.security import UserRole
from app.db.session import DbSession
from app.models.usuario import Usuario
from app.services.audit import client_info, registrar_acceso
from app.services.telegram_linking import (
    generate_linking_code,
    hash_linking_code,
    linking_expiry,
)

router = APIRouter()


async def _get_subcontratista(session: DbSession, usuario_id: UUID) -> Usuario:
    usuario = await session.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    if usuario.rol != "subcontratista" or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Solo se puede vincular Telegram a un subcontratista activo",
        )
    return usuario


@router.post("/{usuario_id}/codigo-telegram")
async def generar_codigo_telegram(
    usuario_id: UUID,
    request: Request,
    session: DbSession,
    admin: AuthenticatedUser = Depends(require_roles(UserRole.ADMINISTRADOR)),
) -> dict[str, Any]:
    usuario = await _get_subcontratista(session, usuario_id)
    now = datetime.now(timezone.utc)
    code = generate_linking_code()
    expires_at = linking_expiry(now)
    usuario.codigo_vinculacion_hash = hash_linking_code(
        code,
        secret=get_settings().jwt_secret_key.get_secret_value(),
    )
    usuario.codigo_vinculacion_expira_at = expires_at
    ip, user_agent = client_info(request)
    registrar_acceso(
        session,
        evento="codigo_vinculacion_generado",
        usuario_id=admin.id,
        ip=ip,
        user_agent=user_agent,
        detalle={"usuario_id": str(usuario.id)},
    )
    await session.commit()
    # El código se muestra una sola vez; después solo queda su hash.
    return {"usuario_id": usuario.id, "codigo": code, "expira_at": expires_at.isoformat()}


@router.post("/{usuario_id}/desvincular-telegram")
async def desvincular_telegram(
    usuario_id: UUID,
    request: Request,
    session: DbSession,
    admin: AuthenticatedUser = Depends(require_roles(UserRole.ADMINISTRADOR)),
) -> dict[str, Any]:
    usuario = await _get_subcontratista(session, usuario_id)
    usuario.telegram_chat_id = None
    usuario.codigo_vinculacion_hash = None
    usuario.codigo_vinculacion_expira_at = None
    ip, user_agent = client_info(request)
    registrar_acceso(
        session,
        evento="telegram_desvinculado",
        usuario_id=admin.id,
        ip=ip,
        user_agent=user_agent,
        detalle={"usuario_id": str(usuario.id)},
    )
    await session.commit()
    return {"usuario_id": usuario.id, "telegram_vinculado": False}
