"""Clave de acceso única para abrir la demo en una red compartida. No distingue usuarios ni roles."""
import hashlib
import hmac

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import config

COOKIE = "brickia_acceso"
ruta_acceso = APIRouter()


class Clave(BaseModel):
    clave: str


def _huella(clave: str) -> str:
    return hashlib.sha256(f"brickia:{clave}".encode()).hexdigest()


def _coincide(valor: str, esperado: str) -> bool:
    return hmac.compare_digest(valor.encode(), esperado.encode())


@ruta_acceso.post("/api/acceso", status_code=204)
def entrar(datos: Clave) -> Response:
    if config.CLAVE_ACCESO and not _coincide(datos.clave.strip(), config.CLAVE_ACCESO):
        return JSONResponse({"detail": "La clave no es correcta."}, status_code=401)
    respuesta = Response(status_code=204)
    respuesta.set_cookie(
        COOKIE,
        _huella(config.CLAVE_ACCESO),
        max_age=7 * 86400,
        httponly=True,
        samesite="strict",
        secure=config.EN_RENDER,
    )
    return respuesta


async def exigir_clave(peticion: Request, continuar):  # noqa: ANN001, ANN201
    """Protege los datos. La web compilada es pública, pero sin la clave no muestra nada."""
    ruta = peticion.url.path
    if config.CLAVE_ACCESO and ruta.startswith("/api") and ruta != "/api/acceso":
        if not _coincide(peticion.cookies.get(COOKIE, ""), _huella(config.CLAVE_ACCESO)):
            return JSONResponse({"detail": "Ingresa la clave de acceso."}, status_code=401)
    return await continuar(peticion)
