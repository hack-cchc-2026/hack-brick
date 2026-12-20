"""Historial, notificaciones y alertas. Se llaman dentro de la transacción del caso."""
from psycopg import Connection

from app.dominio.reglas import CERRADO, umbrales_alcanzados

ADMINISTRADOR = "Administrador"
AGENTE = "Agente de IA"
SISTEMA = "Sistema"


def anotar(bd: Connection, falla_id: int, actor: str, accion: str, detalle: str = "") -> None:
    bd.execute(
        "insert into historial (falla_id, actor, accion, detalle) values (%s, %s, %s, %s)",
        (falla_id, actor, accion, detalle),
    )


def notificar(
    bd: Connection,
    tipo: str,
    titulo: str,
    mensaje: str,
    *,
    falla_id: int | None = None,
    alerta_id: int | None = None,
    propietario_id: int | None = None,
) -> None:
    """Sin propietario, la notificación es para el administrador."""
    bd.execute(
        """insert into notificaciones (propietario_id, tipo, titulo, mensaje, falla_id, alerta_id)
           values (%s, %s, %s, %s, %s, %s)""",
        (propietario_id, tipo, titulo, mensaje, falla_id, alerta_id),
    )


def evaluar_alertas(bd: Connection, permiso_id: int) -> None:
    """Crea una sola alerta por umbral y permiso. Nunca las borra."""
    datos = bd.execute(
        """select p.numero, p.proyecto, count(distinct fp.propietario_id) as propietarios,
                  min(case f.riesgo when 'alto' then 1 when 'medio' then 2 else 3 end) as riesgo
             from permisos_edificacion p
             join fallas f on f.permiso_id = p.id and f.estado <> %s
             join fallas_propietarios fp on fp.falla_id = f.id
            where p.id = %s group by p.id""",
        (CERRADO, permiso_id),
    ).fetchone()
    if not datos:
        return
    riesgo = {1: "alto", 2: "medio", 3: "bajo"}[datos["riesgo"]]
    for umbral in umbrales_alcanzados(datos["propietarios"]):
        alerta = bd.execute(
            """insert into alertas (permiso_id, umbral, propietarios_afectados, riesgo)
               values (%s, %s, %s, %s) on conflict (permiso_id, umbral) do nothing returning id""",
            (permiso_id, umbral, datos["propietarios"], riesgo),
        ).fetchone()
        if alerta:
            cierre = (
                "Se alcanzó el umbral de demanda colectiva de la Ley 20.443."
                if umbral == 6
                else "La demanda colectiva es posible desde 6 (Ley 20.443)."
            )
            notificar(
                bd,
                "alerta",
                f"{datos['propietarios']} propietarios afectados en {datos['proyecto']}",
                f"Permiso {datos['numero']}. {cierre}",
                alerta_id=alerta["id"],
            )
