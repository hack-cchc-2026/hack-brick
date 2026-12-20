"""Lecturas para la interfaz. Cada pantalla usa una sola consulta, porque la base es remota."""
from app.bd import transaccion
from app.dominio.catalogo import CATALOGO
from app.dominio.reglas import CERRADO, DIAGNOSTICO
from app.errores import NoExiste
from app.servicios.fallas import hay_alternativa

_COLUMNAS = """
       f.id, f.folio, f.recinto, f.descripcion, f.estado, f.codigo, f.categoria, f.riesgo, f.severidad,
       f.analisis_estado, f.rechazos_servicio, f.requiere_revision_manual, f.fecha_reporte, f.plazo_solucion,
       f.fecha_solucion, f.permiso_id, f.propietario_id, p.unidad, p.nombre as propietario, pe.numero as permiso,
       pe.proyecto, s.nombre as subcontratista,
       (select count(*) from fallas_propietarios x where x.falla_id = f.id) as afectados,
       (select x.id from fotos x where x.falla_id = f.id order by x.id desc limit 1) as foto_id,
       (select x.tipo from fotos x where x.falla_id = f.id and x.estado = 'pendiente'
         order by x.id desc limit 1) as foto_pendiente"""

_ORIGEN = """
  from fallas f
  join propietarios p on p.id = f.propietario_id
  join permisos_edificacion pe on pe.id = f.permiso_id
  left join subcontratistas s on s.id = f.subcontratista_id"""

_DETALLE = """
       f.analisis,
       (select coalesce(json_agg(json_build_object('id', x.id, 'tipo', x.tipo, 'estado', x.estado,
               'motivo_rechazo', x.motivo_rechazo, 'comentario', x.comentario, 'comparacion', x.comparacion,
               'creada_en', x.creada_en) order by x.id), '[]') from fotos x where x.falla_id = f.id) as fotos,
       (select json_build_object('id', x.id, 'estado', x.estado, 'puntaje', x.puntaje,
               'justificacion', x.justificacion, 'plazo_sugerido', x.plazo_sugerido, 'nombre', c.nombre)
          from propuestas x join subcontratistas c on c.id = x.subcontratista_id
         where x.falla_id = f.id order by x.id desc limit 1) as propuesta,
       (select coalesce(json_agg(json_build_object('actor', x.actor, 'accion', x.accion, 'detalle', x.detalle,
               'creada_en', x.creada_en) order by x.id desc), '[]') from historial x where x.falla_id = f.id)
         as historial,
       (select coalesce(json_agg(json_build_object('id', x.id, 'creada_en', x.creada_en) order by x.id desc), '[]')
          from fichas x where x.falla_id = f.id) as fichas,
       (select coalesce(json_agg(json_build_object('id', x.id, 'nombre', x.nombre, 'unidad', x.unidad,
               'afectado', exists (select 1 from fallas_propietarios y
                                    where y.falla_id = f.id and y.propietario_id = x.id)) order by x.unidad), '[]')
          from propietarios x where x.permiso_id = f.permiso_id) as vecinos,"""


def _con_nombre(fila: dict) -> dict:
    tipo = CATALOGO.get(fila["codigo"] or "")
    return {**fila, "tipo": tipo.nombre if tipo else None}


def listar_fallas(permiso: int | None, propietario: int | None, orden: str) -> list[dict]:
    criterio = "f.rechazos_servicio desc" if orden == "rechazos" else "f.fecha_reporte desc"
    filtro = """ where (%(permiso)s::bigint is null or f.permiso_id = %(permiso)s)
                   and (%(propietario)s::bigint is null or f.propietario_id = %(propietario)s)
                 order by f.requiere_revision_manual desc, """
    with transaccion() as bd:
        filas = bd.execute(
            f"select {_COLUMNAS} {_ORIGEN} {filtro} {criterio}, f.id desc",
            {"permiso": permiso, "propietario": propietario},
        ).fetchall()
    return [_con_nombre(fila) for fila in filas]


def obtener_falla(falla_id: int) -> dict:
    with transaccion() as bd:
        falla = bd.execute(f"select {_DETALLE} {_COLUMNAS} {_ORIGEN} where f.id = %s", (falla_id,)).fetchone()
        if not falla:
            raise NoExiste("El caso no existe.")
        falla["hay_alternativa"] = falla["estado"] == DIAGNOSTICO and hay_alternativa(bd, falla)
    return _con_nombre(falla)


def listar_propietarios() -> list[dict]:
    with transaccion() as bd:
        return bd.execute(
            """select p.id, p.nombre, p.unidad, pe.proyecto, pe.numero as permiso,
                      (select count(*) from fallas f where f.propietario_id = p.id) as fallas
                 from propietarios p join permisos_edificacion pe on pe.id = p.permiso_id order by p.id"""
        ).fetchall()


def listar_permisos() -> list[dict]:
    with transaccion() as bd:
        filas = bd.execute(
            """select pe.id, pe.numero, pe.proyecto, pe.comuna,
                      (select count(*) from fallas f where f.permiso_id = pe.id) as casos,
                      (select count(*) from fallas f where f.permiso_id = pe.id and f.estado <> %(c)s) as no_resueltas,
                      (select count(distinct x.propietario_id) from fallas f
                         join fallas_propietarios x on x.falla_id = f.id
                        where f.permiso_id = pe.id and f.estado <> %(c)s) as propietarios_afectados,
                      (select json_build_object('id', f.id, 'folio', f.folio, 'codigo', f.codigo, 'afectados', count(*))
                         from fallas f join fallas_propietarios x on x.falla_id = f.id
                        where f.permiso_id = pe.id and f.estado <> %(c)s
                        group by f.id order by count(*) desc, f.id limit 1) as mayor_falla
                 from permisos_edificacion pe order by pe.id""",
            {"c": CERRADO},
        ).fetchall()
    for fila in filas:
        if fila["mayor_falla"]:
            fila["mayor_falla"] = _con_nombre(fila["mayor_falla"])
    return filas


def listar_alertas(limite: int) -> dict:
    with transaccion() as bd:
        filas = bd.execute(
            """select a.*, pe.numero as permiso, pe.proyecto, pe.comuna, count(*) over () as total
                 from alertas a join permisos_edificacion pe on pe.id = a.permiso_id
                order by case a.riesgo when 'alto' then 1 when 'medio' then 2 else 3 end, a.umbral desc, a.id desc
                limit %s""",
            (limite,),
        ).fetchall()
    total = filas[0]["total"] if filas else 0
    return {"total": total, "alertas": [{k: v for k, v in fila.items() if k != "total"} for fila in filas]}


def listar_notificaciones(propietario: int | None) -> list[dict]:
    with transaccion() as bd:
        return bd.execute(
            """select n.*, extract(epoch from now() - n.creada_en)::float as antiguedad, a.permiso_id
                 from notificaciones n left join alertas a on a.id = n.alerta_id
                where n.propietario_id is not distinct from %s::bigint order by n.id desc limit 100""",
            (propietario,),
        ).fetchall()


def marcar_leida(notificacion_id: int) -> None:
    with transaccion() as bd:
        bd.execute("update notificaciones set leida = true where id = %s", (notificacion_id,))


def _ruta(consulta: str, archivo_id: int) -> str:
    with transaccion() as bd:
        fila = bd.execute(consulta, (archivo_id,)).fetchone()
    if not fila:
        raise NoExiste("El archivo no existe.")
    return fila["ruta"]


def ruta_foto(foto_id: int) -> str:
    return _ruta("select ruta from fotos where id = %s", foto_id)


def ruta_ficha(ficha_id: int) -> str:
    return _ruta("select ruta from fichas where id = %s", ficha_id)
