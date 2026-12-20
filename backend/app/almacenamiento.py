"""Archivos privados en Supabase Storage."""
from functools import lru_cache

import httpx

from app import config
from app.errores import ServicioCaido

_cliente = httpx.Client(timeout=20)


def _direccion(ruta: str) -> str:
    return f"{config.SUPABASE_URL}/storage/v1/object/{config.BUCKET}/{ruta}"


def _cabeceras() -> dict[str, str]:
    return {"Authorization": f"Bearer {config.SUPABASE_CLAVE}", "apikey": config.SUPABASE_CLAVE}


def guardar(ruta: str, contenido: bytes, tipo: str) -> None:
    try:
        respuesta = _cliente.post(_direccion(ruta), content=contenido, headers={**_cabeceras(), "Content-Type": tipo})
        respuesta.raise_for_status()
    except httpx.HTTPError as error:
        raise ServicioCaido("No se pudo guardar el archivo. Inténtalo de nuevo.") from error


@lru_cache(maxsize=128)
def leer(ruta: str) -> bytes:
    """Las rutas son únicas y no se sobrescriben, por eso se pueden conservar en memoria."""
    try:
        respuesta = _cliente.get(_direccion(ruta), headers=_cabeceras())
        respuesta.raise_for_status()
    except httpx.HTTPError as error:
        raise ServicioCaido("No se pudo leer el archivo.") from error
    return respuesta.content
