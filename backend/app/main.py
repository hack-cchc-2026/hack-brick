"""Punto de entrada: uvicorn app.main:app"""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.bd import pool
from app.errores import ErrorNegocio
from app.rutas import rutas
from app.servicios.agente import recuperar_pendientes


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    pool.open(wait=True, timeout=30)
    recuperar_pendientes()
    yield
    pool.close()


app = FastAPI(title="BrickIA", lifespan=ciclo_de_vida)
app.include_router(rutas)


@app.exception_handler(ErrorNegocio)
async def responder_error(_: Request, error: ErrorNegocio) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=error.codigo)
