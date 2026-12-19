from fastapi import APIRouter

from app.api.endpoints import actas, auth, dashboard, observaciones, plano, usuarios

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(plano.router, prefix="/plano", tags=["plano"])
api_router.include_router(observaciones.router, prefix="/observaciones", tags=["observaciones"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(actas.router, prefix="/actas", tags=["actas"])
api_router.include_router(usuarios.router, prefix="/usuarios", tags=["usuarios"])
