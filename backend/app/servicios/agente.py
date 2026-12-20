"""Trabajo del agente en segundo plano: analiza la foto y avisa al administrador.

El aviso sale antes de 10 segundos aunque el modelo tarde más o no responda.
"""
import logging
import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, wait

from psycopg.types.json import Jsonb

from app import almacenamiento
from app.bd import transaccion
from app.dominio.catalogo import CATALOGO
from app.dominio.reglas import DETECTADO
from app.servicios import ia
from app.servicios.registros import AGENTE, SISTEMA, anotar, evaluar_alertas, notificar

registro = logging.getLogger(__name__)
ESPERA_ANTES_DE_AVISAR = 4.0
_consultas = ThreadPoolExecutor(max_workers=8, thread_name_prefix="gemini")


def en_segundo_plano(funcion: Callable[..., None], *argumentos: object) -> None:
    def ejecutar() -> None:
        try:
            funcion(*argumentos)
        except Exception:  # noqa: BLE001
            registro.exception("Falló un trabajo en segundo plano")

    threading.Thread(target=ejecutar, daemon=True).start()


def _termino(futuro: Future) -> bool:
    return bool(wait([futuro], timeout=ESPERA_ANTES_DE_AVISAR).done)


# --- Foto del problema ---------------------------------------------------------


def consultar_analisis(foto: bytes, recinto: str, descripcion: str) -> Future:
    return _consultas.submit(ia.analizar, foto, recinto, descripcion)


def entregar_analisis(falla_id: int, futuro: Future) -> None:
    en_segundo_plano(_entregar, falla_id, futuro)


def _entregar(falla_id: int, futuro: Future) -> None:
    if _termino(futuro):
        _guardar_analisis(falla_id, futuro.result())
        _avisar_solicitud(falla_id)
    else:
        _avisar_solicitud(falla_id)
        _guardar_analisis(falla_id, futuro.result())


def _guardar_analisis(falla_id: int, analisis: ia.Analisis | None) -> None:
    with transaccion() as bd:
        falla = bd.execute("select * from fallas where id = %s for update", (falla_id,)).fetchone()
        # Si el administrador ya decidió, su clasificación prevalece.
        if not falla or falla["estado"] != DETECTADO or falla["analisis_estado"] != "en_curso":
            return
        if analisis is None:
            bd.execute("update fallas set analisis_estado = 'no_disponible' where id = %s", (falla_id,))
            anotar(bd, falla_id, SISTEMA, "Análisis no disponible", "El administrador debe clasificar la falla.")
            return
        tipo = CATALOGO.get(analisis.codigo)
        clasificacion = (tipo.codigo, tipo.categoria, tipo.riesgo, analisis.severidad) if tipo else (None,) * 4
        bd.execute(
            """update fallas set analisis_estado = 'listo', analisis = %s, codigo = %s, categoria = %s,
                      riesgo = %s, severidad = %s where id = %s""",
            (Jsonb(analisis.model_dump()), *clasificacion, falla_id),
        )
        anotar(bd, falla_id, AGENTE, "Analizó la foto", tipo.nombre if tipo else "No reconoció una falla del catálogo")


def _avisar_solicitud(falla_id: int) -> None:
    with transaccion() as bd:
        datos = bd.execute(
            """select f.recinto, f.codigo, f.analisis_estado, f.permiso_id, p.unidad, pe.proyecto
                 from fallas f join propietarios p on p.id = f.propietario_id
                 join permisos_edificacion pe on pe.id = f.permiso_id where f.id = %s""",
            (falla_id,),
        ).fetchone()
        tipo = CATALOGO.get(datos["codigo"] or "")
        sin_reconocer = "Foto sin falla reconocida" if datos["analisis_estado"] == "listo" else "Nueva falla reportada"
        mensaje = f"{datos['unidad']}, {datos['recinto']}. {datos['proyecto']}."
        notificar(bd, "solicitud", tipo.nombre if tipo else sin_reconocer, mensaje, falla_id=falla_id)
    with transaccion() as bd:
        evaluar_alertas(bd, datos["permiso_id"])


# --- Foto «después» ------------------------------------------------------------


def iniciar_comparacion(falla_id: int, foto_id: int, despues: bytes) -> None:
    en_segundo_plano(_comparar, falla_id, foto_id, despues)


def _comparar(falla_id: int, foto_id: int, despues: bytes) -> None:
    with transaccion() as bd:
        datos = bd.execute(
            """select f.codigo, f.recinto, p.unidad,
                      (select ruta from fotos where falla_id = f.id and tipo = 'problema' and estado = 'aprobada'
                        order by id desc limit 1) as antes
                 from fallas f join propietarios p on p.id = f.propietario_id where f.id = %s""",
            (falla_id,),
        ).fetchone()

    def consultar() -> ia.Comparacion | None:
        if not datos["antes"]:
            return None
        return ia.comparar(almacenamiento.leer(datos["antes"]), despues, CATALOGO[datos["codigo"]].nombre)

    futuro = _consultas.submit(consultar)
    _termino(futuro)
    with transaccion() as bd:
        mensaje = f"{datos['unidad']}, {datos['recinto']}. Llegó la foto «después»."
        notificar(bd, "despues", "Reparación por validar", mensaje, falla_id=falla_id)
    comparacion = futuro.result()
    if comparacion:
        with transaccion() as bd:
            bd.execute("update fotos set comparacion = %s where id = %s", (Jsonb(comparacion.model_dump()), foto_id))


# --- Recuperación --------------------------------------------------------------


def recuperar_pendientes() -> None:
    """Al iniciar, libera los análisis que quedaron a medias si el servidor se detuvo."""
    with transaccion() as bd:
        pendientes = bd.execute("select id from fallas where analisis_estado = 'en_curso'").fetchall()
    for falla in pendientes:
        _guardar_analisis(falla["id"], None)
        _avisar_solicitud(falla["id"])
