"""Punto de entrada: uvicorn app.main:app"""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.acceso import exigir_clave, ruta_acceso
from app.bd import pool
from app.errores import ErrorNegocio
from app.rutas import rutas
from app.servicios.agente import recuperar_pendientes


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    config.exigir_clave_si_es_publica()
    pool.open(wait=True, timeout=30)
    recuperar_pendientes()
    yield
    pool.close()


# La documentación queda bajo /api para que también exija la clave.
app = FastAPI(
    title="BrickIA", lifespan=ciclo_de_vida, docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None
)
app.include_router(ruta_acceso)
app.include_router(rutas)
app.middleware("http")(exigir_clave)


@app.exception_handler(ErrorNegocio)
async def responder_error(_: Request, error: ErrorNegocio) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.codigo)


# Publicada, la API entrega la web ya compilada. En desarrollo la entrega Vite.
WEB = config.RAIZ.parent / "frontend" / "dist"
if WEB.is_dir():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
