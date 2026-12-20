"""Rutas HTTP. El contrato está en docs/plan-demo.md."""
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Query, Response, UploadFile
from pydantic import BaseModel

from app import almacenamiento, imagenes
from app.dominio.catalogo import CATALOGO, RECINTOS
from app.dominio.reglas import DIAS_POR_SEVERIDAD
from app.servicios import consultas, fallas, ficha, ia

rutas = APIRouter(prefix="/api")


class DecisionFoto(BaseModel):
    aprobada: bool
    motivo: str | None = None
    codigo: str | None = None
    severidad: str | None = None


class AprobacionPropuesta(BaseModel):
    plazo: date


class RechazoPropuesta(BaseModel):
    motivo: str | None = None


class Afectados(BaseModel):
    propietarios: list[int]


def _leer(archivo: UploadFile) -> bytes:
    return archivo.file.read(imagenes.TAMANO_MAXIMO + 1)


@rutas.get("/salud")
def salud() -> dict:
    return {"estado": "ok", "ia_configurada": ia.disponible()}


@rutas.get("/catalogo")
def catalogo() -> dict:
    tipos = [tipo.como_dict() for tipo in CATALOGO.values()]
    return {"tipos": tipos, "recintos": RECINTOS, "severidades": DIAS_POR_SEVERIDAD}


@rutas.get("/propietarios")
def propietarios() -> list[dict]:
    return consultas.listar_propietarios()


@rutas.post("/propietarios/{propietario_id}/fallas", status_code=201)
def reportar(
    propietario_id: int,
    foto: Annotated[UploadFile, File()],
    recinto: Annotated[str, Form()],
    descripcion: Annotated[str, Form()] = "",
) -> dict:
    return {"id": fallas.reportar(propietario_id, _leer(foto), recinto, descripcion)}


@rutas.get("/fallas")
def listar_fallas(
    permiso: int | None = None,
    propietario: int | None = None,
    orden: Literal["fecha", "rechazos"] = "fecha",
) -> list[dict]:
    return consultas.listar_fallas(permiso, propietario, orden)


@rutas.get("/fallas/{falla_id}")
def obtener_falla(falla_id: int) -> dict:
    return consultas.obtener_falla(falla_id)


@rutas.post("/fallas/{falla_id}/fotos", status_code=201)
def enviar_foto(falla_id: int, foto: Annotated[UploadFile, File()], comentario: Annotated[str, Form()] = "") -> dict:
    fallas.enviar_foto(falla_id, _leer(foto), comentario)
    return consultas.obtener_falla(falla_id)


@rutas.post("/fallas/{falla_id}/decision-foto")
def decidir_foto(falla_id: int, datos: DecisionFoto) -> dict:
    fallas.decidir_foto(falla_id, datos.aprobada, datos.motivo, datos.codigo, datos.severidad)
    return consultas.obtener_falla(falla_id)


@rutas.post("/fallas/{falla_id}/propuesta/aprobar")
def aprobar_propuesta(falla_id: int, datos: AprobacionPropuesta) -> dict:
    fallas.aprobar_propuesta(falla_id, datos.plazo)
    return consultas.obtener_falla(falla_id)


@rutas.post("/fallas/{falla_id}/propuesta/rechazar")
def rechazar_propuesta(falla_id: int, datos: RechazoPropuesta) -> dict:
    fallas.rechazar_propuesta(falla_id, datos.motivo)
    return consultas.obtener_falla(falla_id)


@rutas.post("/fallas/{falla_id}/propuesta/siguiente")
def pedir_siguiente(falla_id: int) -> dict:
    fallas.pedir_siguiente(falla_id)
    return consultas.obtener_falla(falla_id)


@rutas.put("/fallas/{falla_id}/afectados")
def definir_afectados(falla_id: int, datos: Afectados) -> dict:
    fallas.definir_afectados(falla_id, datos.propietarios)
    return consultas.obtener_falla(falla_id)


@rutas.post("/fallas/{falla_id}/ficha", status_code=201)
def generar_ficha(falla_id: int) -> dict:
    ficha.generar(falla_id)
    return consultas.obtener_falla(falla_id)


@rutas.get("/fotos/{foto_id}")
def ver_foto(foto_id: int) -> Response:
    return Response(almacenamiento.leer(consultas.ruta_foto(foto_id)), media_type="image/jpeg")


@rutas.get("/fichas/{ficha_id}")
def ver_ficha(ficha_id: int) -> Response:
    ruta = consultas.ruta_ficha(ficha_id)
    cabeceras = {"Content-Disposition": f'inline; filename="{ruta.rsplit("/", 1)[-1]}"'}
    return Response(almacenamiento.leer(ruta), media_type="application/pdf", headers=cabeceras)


@rutas.get("/permisos")
def permisos() -> list[dict]:
    return consultas.listar_permisos()


@rutas.get("/alertas")
def alertas(limite: Annotated[int, Query(ge=1, le=1000)] = 10) -> dict:
    return consultas.listar_alertas(limite)


@rutas.get("/notificaciones")
def notificaciones(propietario: int | None = None) -> list[dict]:
    return consultas.listar_notificaciones(propietario)


@rutas.post("/notificaciones/{notificacion_id}/leer", status_code=204)
def leer_notificacion(notificacion_id: int) -> None:
    consultas.marcar_leida(notificacion_id)
