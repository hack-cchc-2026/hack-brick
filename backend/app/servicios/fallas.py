"""Casos de uso sobre una falla. Cada función pública valida el estado con la fila bloqueada."""
from datetime import date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from psycopg import Connection

from app import almacenamiento, imagenes
from app.bd import transaccion
from app.dominio import reglas
from app.dominio.catalogo import CATALOGO, RECINTOS
from app.dominio.seleccion import Candidato, recomendar
from app.errores import ErrorNegocio, EstadoInvalido, NoExiste
from app.servicios import agente, correo
from app.servicios.registros import ADMINISTRADOR, AGENTE, SISTEMA, anotar, evaluar_alertas, notificar

CHILE = ZoneInfo("America/Santiago")


def hoy() -> date:
    return datetime.now(CHILE).date()


def _bloquear(bd: Connection, falla_id: int) -> dict:
    falla = bd.execute("select * from fallas where id = %s for update", (falla_id,)).fetchone()
    if not falla:
        raise NoExiste("El caso no existe.")
    return falla


def _subir(foto: bytes, propietario_id: int) -> str:
    ruta = f"demo/propietario-{propietario_id}/{uuid4().hex}.jpg"
    almacenamiento.guardar(ruta, foto, "image/jpeg")
    return ruta


# --- Propietario ---------------------------------------------------------------


def reportar(propietario_id: int, contenido: bytes, recinto: str, descripcion: str) -> int:
    if recinto not in RECINTOS:
        raise ErrorNegocio("Elige un recinto de la lista.")
    descripcion = descripcion.strip()[:1000]
    foto = imagenes.normalizar(contenido)
    # El modelo empieza mientras la foto se guarda, para que la solicitud llegue antes.
    analisis = agente.consultar_analisis(foto, recinto, descripcion)
    ruta = _subir(foto, propietario_id)
    with transaccion() as bd:
        propietario = bd.execute("select * from propietarios where id = %s", (propietario_id,)).fetchone()
        if not propietario:
            raise NoExiste("La unidad no existe.")
        falla_id = bd.execute(
            """insert into fallas (permiso_id, propietario_id, recinto, descripcion)
               values (%s, %s, %s, %s) returning id""",
            (propietario["permiso_id"], propietario_id, recinto, descripcion),
        ).fetchone()["id"]
        folio = f"RNC-{hoy():%Y-%m%d}-{falla_id:03d}"
        bd.execute("update fallas set folio = %s where id = %s", (folio, falla_id))
        bd.execute("insert into fallas_propietarios values (%s, %s)", (falla_id, propietario_id))
        bd.execute("insert into fotos (falla_id, tipo, ruta) values (%s, 'problema', %s)", (falla_id, ruta))
        anotar(bd, falla_id, propietario["nombre"], "Reportó la falla", recinto)
    agente.entregar_analisis(falla_id, analisis)
    return falla_id


def _exigir_foto_permitida(bd: Connection, falla: dict) -> None:
    reglas.exigir_estado(falla["estado"], reglas.MAS_EVIDENCIA, reglas.REPARACION)
    if bd.execute("select 1 from fotos where falla_id = %s and estado = 'pendiente'", (falla["id"],)).fetchone():
        raise EstadoInvalido("Ya hay una foto esperando la revisión del administrador.")


def enviar_foto(falla_id: int, contenido: bytes, comentario: str) -> None:
    """Nueva foto del problema o foto «después», según el estado del caso."""
    comentario = comentario.strip()[:1000]
    with transaccion() as bd:
        previa = _bloquear(bd, falla_id)
        _exigir_foto_permitida(bd, previa)
    foto = imagenes.normalizar(contenido)
    analisis = None
    if previa["estado"] == reglas.MAS_EVIDENCIA:
        analisis = agente.consultar_analisis(foto, previa["recinto"], comentario or previa["descripcion"])
    ruta = _subir(foto, previa["propietario_id"])
    with transaccion() as bd:
        falla = _bloquear(bd, falla_id)
        _exigir_foto_permitida(bd, falla)
        if falla["estado"] != previa["estado"]:
            raise EstadoInvalido("El caso cambió mientras se enviaba la foto. Inténtalo de nuevo.")
        es_despues = analisis is None
        autor = bd.execute("select nombre from propietarios where id = %s", (falla["propietario_id"],)).fetchone()
        foto_id = bd.execute(
            "insert into fotos (falla_id, tipo, ruta, comentario) values (%s, %s, %s, %s) returning id",
            (falla_id, "despues" if es_despues else "problema", ruta, comentario),
        ).fetchone()["id"]
        if es_despues:
            anotar(bd, falla_id, autor["nombre"], "Envió la foto «después»", comentario)
        else:
            bd.execute(
                """update fallas set estado = %s, analisis_estado = 'en_curso', analisis = null, codigo = null,
                          categoria = null, riesgo = null, severidad = null where id = %s""",
                (reglas.DETECTADO, falla_id),
            )
            anotar(bd, falla_id, autor["nombre"], "Envió una nueva foto del problema", comentario)
    if es_despues:
        agente.iniciar_comparacion(falla_id, foto_id, foto)
    else:
        agente.entregar_analisis(falla_id, analisis)


# --- Administrador: fotos ------------------------------------------------------


def decidir_foto(
    falla_id: int, aprobada: bool, motivo: str | None, codigo: str | None, severidad: str | None
) -> None:
    motivo_limpio = "" if aprobada else reglas.exigir_motivo(motivo)
    with transaccion() as bd:
        falla = _bloquear(bd, falla_id)
        reglas.exigir_estado(falla["estado"], reglas.DETECTADO, reglas.REPARACION)
        foto = bd.execute(
            "select * from fotos where falla_id = %s and estado = 'pendiente' order by id desc limit 1", (falla_id,)
        ).fetchone()
        if not foto:
            raise EstadoInvalido("No hay una foto pendiente de revisión.")
        bd.execute(
            "update fotos set estado = %s, motivo_rechazo = %s where id = %s",
            ("aprobada" if aprobada else "rechazada", motivo_limpio or None, foto["id"]),
        )
        if foto["tipo"] == "problema":
            if aprobada:
                _aprobar_problema(bd, falla, codigo, severidad)
            else:
                _rechazar_problema(bd, falla, motivo_limpio)
        elif aprobada:
            _cerrar(bd, falla)
        else:
            _rechazar_servicio(bd, falla, motivo_limpio)


def _aprobar_problema(bd: Connection, falla: dict, codigo: str | None, severidad: str | None) -> None:
    tipo = CATALOGO.get(codigo or falla["codigo"] or "")
    if not tipo:
        raise ErrorNegocio("Elige el tipo de falla antes de aprobar la foto.")
    cambio_tipo = tipo.codigo != falla["codigo"]
    severidad = severidad or (None if cambio_tipo else falla["severidad"]) or reglas.SEVERIDAD_POR_RIESGO[tipo.riesgo]
    if severidad not in reglas.DIAS_POR_SEVERIDAD:
        raise ErrorNegocio("La severidad no es válida.")
    analisis = "no_disponible" if falla["analisis_estado"] == "en_curso" else falla["analisis_estado"]
    bd.execute(
        """update fallas set estado = %s, codigo = %s, categoria = %s, riesgo = %s, severidad = %s,
                  analisis_estado = %s where id = %s""",
        (reglas.DIAGNOSTICO, tipo.codigo, tipo.categoria, tipo.riesgo, severidad, analisis, falla["id"]),
    )
    anotar(bd, falla["id"], ADMINISTRADOR, "Aprobó la foto del problema", tipo.nombre)
    if falla["codigo"] and cambio_tipo:
        anotar(bd, falla["id"], ADMINISTRADOR, "Corrigió la clasificación", f"{falla['codigo']} a {tipo.codigo}")
    if not _proponer(bd, {**falla, "categoria": tipo.categoria, "severidad": severidad}):
        raise EstadoInvalido("No hay subcontratistas activos para esta especialidad.")


def _rechazar_problema(bd: Connection, falla: dict, motivo: str) -> None:
    analisis = "no_disponible" if falla["analisis_estado"] == "en_curso" else falla["analisis_estado"]
    bd.execute(
        "update fallas set estado = %s, analisis_estado = %s where id = %s",
        (reglas.MAS_EVIDENCIA, analisis, falla["id"]),
    )
    anotar(bd, falla["id"], ADMINISTRADOR, "Rechazó la foto del problema", motivo)
    notificar(
        bd, "rechazo", "Necesitamos otra foto", motivo,
        falla_id=falla["id"], propietario_id=falla["propietario_id"],
    )


def _cerrar(bd: Connection, falla: dict) -> None:
    bd.execute(
        "update fallas set estado = %s, fecha_solucion = now(), requiere_revision_manual = false where id = %s",
        (reglas.CERRADO, falla["id"]),
    )
    a_tiempo = falla["plazo_solucion"] is not None and hoy() <= falla["plazo_solucion"]
    bd.execute(
        """update subcontratistas set trabajos_terminados = trabajos_terminados + 1,
                  trabajos_a_tiempo = trabajos_a_tiempo + %s where id = %s""",
        (int(a_tiempo), falla["subcontratista_id"]),
    )
    anotar(bd, falla["id"], ADMINISTRADOR, "Aprobó la reparación y cerró el caso")
    if falla["requiere_revision_manual"]:
        anotar(bd, falla["id"], SISTEMA, "Quitó la etiqueta de revisión manual")
    notificar(
        bd, "cierre", "Tu caso quedó cerrado", f"{falla['folio']}. La reparación fue validada.",
        falla_id=falla["id"], propietario_id=falla["propietario_id"],
    )


def _rechazar_servicio(bd: Connection, falla: dict, motivo: str) -> None:
    rechazos = falla["rechazos_servicio"] + 1
    revision = reglas.requiere_revision(rechazos)
    bd.execute(
        "update fallas set estado = %s, rechazos_servicio = %s, requiere_revision_manual = %s where id = %s",
        (reglas.DIAGNOSTICO, rechazos, revision, falla["id"]),
    )
    bd.execute("update subcontratistas set rechazos = rechazos + 1 where id = %s", (falla["subcontratista_id"],))
    bd.execute("update propuestas set estado = 'rechazada' where falla_id = %s and estado = 'aprobada'", (falla["id"],))
    anotar(bd, falla["id"], ADMINISTRADOR, "Rechazó el servicio y reabrió el caso", motivo)
    if revision and not falla["requiere_revision_manual"]:
        anotar(bd, falla["id"], SISTEMA, "Marcó «requiere revisión manual»", f"{rechazos} rechazos de servicio")
    notificar(
        bd, "rechazo", "La reparación no fue aprobada", f"{motivo}. Pediremos otra foto cuando se repare de nuevo.",
        falla_id=falla["id"], propietario_id=falla["propietario_id"],
    )


# --- Administrador: subcontratista ---------------------------------------------


def _elegir(bd: Connection, falla_id: int, categoria: str):
    """El mejor candidato de la especialidad que aún no se propuso para este caso."""
    filas = bd.execute(
        """select s.id, s.nombre, s.capacidad, s.trabajos_terminados, s.trabajos_a_tiempo, s.rechazos,
                  (select count(*) from fallas f where f.subcontratista_id = s.id and f.estado = %s) as casos_activos
             from subcontratistas s where s.activo and s.especialidad = %s
              and not exists (select 1 from propuestas p where p.falla_id = %s and p.subcontratista_id = s.id)""",
        (reglas.REPARACION, categoria, falla_id),
    ).fetchall()
    return recomendar([Candidato(**fila) for fila in filas], set())


def hay_alternativa(bd: Connection, falla: dict) -> bool:
    return _elegir(bd, falla["id"], falla["categoria"]) is not None


def _proponer(bd: Connection, falla: dict) -> bool:
    eleccion = _elegir(bd, falla["id"], falla["categoria"])
    if not eleccion:
        return False
    plazo = reglas.plazo_sugerido(falla["severidad"], hoy())
    bd.execute(
        """insert into propuestas (falla_id, subcontratista_id, puntaje, justificacion, plazo_sugerido)
           values (%s, %s, %s, %s, %s)""",
        (falla["id"], eleccion.candidato.id, eleccion.puntaje, eleccion.justificacion, plazo),
    )
    detalle = f"{eleccion.candidato.nombre}, {eleccion.puntaje} de 100 puntos"
    anotar(bd, falla["id"], AGENTE, "Propuso un subcontratista", detalle)
    return True


def _ultima_propuesta(bd: Connection, falla_id: int) -> dict:
    propuesta = bd.execute(
        """select p.*, s.nombre from propuestas p join subcontratistas s on s.id = p.subcontratista_id
           where p.falla_id = %s order by p.id desc limit 1""",
        (falla_id,),
    ).fetchone()
    if not propuesta:
        raise EstadoInvalido("El caso no tiene una propuesta.")
    return propuesta


def aprobar_propuesta(falla_id: int, plazo: date) -> None:
    """Asigna al propuesto. Si estaba rechazado, equivale a volver a llamar al mismo."""
    with transaccion() as bd:
        falla = _bloquear(bd, falla_id)
        reglas.exigir_estado(falla["estado"], reglas.DIAGNOSTICO)
        reglas.validar_plazo(plazo, hoy())
        propuesta = _ultima_propuesta(bd, falla_id)
        bd.execute("update propuestas set estado = 'aprobada' where id = %s", (propuesta["id"],))
        bd.execute(
            "update fallas set estado = %s, subcontratista_id = %s, plazo_solucion = %s where id = %s",
            (reglas.REPARACION, propuesta["subcontratista_id"], plazo, falla_id),
        )
        accion = "Volvió a llamar al subcontratista" if propuesta["estado"] == "rechazada" else "Asignó el caso"
        anotar(bd, falla_id, ADMINISTRADOR, accion, f"{propuesta['nombre']}, plazo {plazo:%d-%m-%Y}")
        notificar(
            bd, "asignacion", "Tu reparación está en marcha",
            f"{propuesta['nombre']} tiene plazo hasta el {plazo:%d-%m-%Y}.",
            falla_id=falla_id, propietario_id=falla["propietario_id"],
        )
    correo.enviar_orden(falla_id)


def rechazar_propuesta(falla_id: int, motivo: str | None) -> None:
    with transaccion() as bd:
        falla = _bloquear(bd, falla_id)
        reglas.exigir_estado(falla["estado"], reglas.DIAGNOSTICO)
        propuesta = _ultima_propuesta(bd, falla_id)
        if propuesta["estado"] != "pendiente":
            raise EstadoInvalido("La propuesta ya fue rechazada.")
        bd.execute("update propuestas set estado = 'rechazada' where id = %s", (propuesta["id"],))
        detalle = ". ".join(parte for parte in (propuesta["nombre"], (motivo or "").strip()) if parte)
        anotar(bd, falla_id, ADMINISTRADOR, "Rechazó al subcontratista propuesto", detalle)


def pedir_siguiente(falla_id: int) -> None:
    with transaccion() as bd:
        falla = _bloquear(bd, falla_id)
        reglas.exigir_estado(falla["estado"], reglas.DIAGNOSTICO)
        if _ultima_propuesta(bd, falla_id)["estado"] != "rechazada":
            raise EstadoInvalido("Primero rechaza la propuesta actual.")
        if not _proponer(bd, falla):
            raise EstadoInvalido("No quedan más subcontratistas para esta especialidad.")


def definir_afectados(falla_id: int, propietarios: list[int]) -> None:
    with transaccion() as bd:
        falla = _bloquear(bd, falla_id)
        if falla["estado"] == reglas.CERRADO:
            raise EstadoInvalido("El caso está cerrado.")
        elegidos = sorted({*propietarios, falla["propietario_id"]})
        validos = bd.execute(
            "select count(*) as n from propietarios where id = any(%s) and permiso_id = %s",
            (elegidos, falla["permiso_id"]),
        ).fetchone()["n"]
        if validos != len(elegidos):
            raise ErrorNegocio("Los afectados deben pertenecer al mismo permiso de edificación.")
        bd.execute("delete from fallas_propietarios where falla_id = %s", (falla_id,))
        bd.execute("insert into fallas_propietarios select %s, unnest(%s::bigint[])", (falla_id, elegidos))
        anotar(bd, falla_id, ADMINISTRADOR, "Actualizó los propietarios afectados", f"{len(elegidos)} en total")
        evaluar_alertas(bd, falla["permiso_id"])
