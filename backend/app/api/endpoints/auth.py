from fastapi import APIRouter, HTTPException, Request, status
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy import select

from app.core.security import UserRole, create_access_token
from app.db.session import DbSession
from app.models.usuario import Usuario
from app.schemas.auth import LoginRequest, LoginResponse, UserSummary
from app.services.audit import client_info, registrar_acceso

router = APIRouter()
_password_hash = PasswordHash((BcryptHasher(),))
_FRONTEND_ROLES = {role.value for role in UserRole}


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, request: Request, session: DbSession) -> LoginResponse:
    user = await session.scalar(select(Usuario).where(Usuario.email == str(payload.email).lower()))
    ip, user_agent = client_info(request)
    if (
        user is None
        or not user.activo
        or user.rol not in _FRONTEND_ROLES
        or not _password_hash.verify(payload.password, user.password_hash)
    ):
        # El intento fallido se guarda antes de responder; el email intentado no se registra.
        registrar_acceso(
            session,
            evento="login_fallido",
            usuario_id=user.id if user is not None else None,
            ip=ip,
            user_agent=user_agent,
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    registrar_acceso(session, evento="login_ok", usuario_id=user.id, ip=ip, user_agent=user_agent)
    await session.commit()
    role = UserRole(user.rol)
    return LoginResponse(
        access_token=create_access_token(user_id=user.id, role=role),
        usuario=UserSummary(id=user.id, nombre=user.nombre, rol=role),
    )
