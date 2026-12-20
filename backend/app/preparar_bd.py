"""Crea el esquema y los datos ficticios de la demo.

python -m app.preparar_bd              crea si no existe
python -m app.preparar_bd --reiniciar  borra el esquema de BrickIA y lo crea de nuevo
"""
import sys
from datetime import date, timedelta

import psycopg
from psycopg import Connection, sql
from psycopg.rows import dict_row

from app import config
from app.dominio.catalogo import CATALOGO
from app.dominio.reglas import SEVERIDAD_POR_RIESGO
from app.servicios.registros import anotar, evaluar_alertas

PROYECTOS = [
    ("PE-2024-0187", "Edificio Demo Sur", "Av. Los Aromos 1450", "Ñuñoa"),
    ("PE-2023-0912", "Condominio Las Lomas", "Camino El Alba 320", "Puente Alto"),
    ("PE-2023-0455", "Edificio Parque Norte", "Av. Recoleta 2890", "Recoleta"),
    ("PE-2024-0031", "Edificio Vista Mar", "Av. Borgoño 1120", "Viña del Mar"),
    ("PE-2022-1203", "Condominio El Roble", "Los Robles 88", "Rancagua"),
    ("PE-2023-0778", "Edificio Plaza Central", "San Martín 640", "Concepción"),
    ("PE-2024-0266", "Edificio Andes", "Irarrázaval 3010", "Ñuñoa"),
]
UNIDADES = ["Depto 401", "Depto 402", "Depto 301", "Depto 302", "Depto 201", "Depto 202", "Depto 101", "Depto 102"]
NOMBRES = [
    "Camila Rojas", "Andrés Soto", "Valentina Muñoz", "Diego Pérez",
    "Javiera Silva", "Matías Contreras", "Francisca Díaz", "Sebastián Morales",
]
# Nombre, especialidad, capacidad, trabajos terminados, a tiempo y rechazos.
SUBCONTRATISTAS = [
    ("Revestimientos Maipo", "ceramicas", 12, 48, 46, 1),
    ("Cerámicas Andina", "ceramicas", 10, 35, 30, 2),
    ("Terminaciones del Sur", "ceramicas", 8, 22, 16, 4),
    ("Puertas y Marcos Cordillera", "puertas", 10, 40, 38, 1),
    ("Carpintería Los Boldos", "puertas", 8, 27, 23, 2),
    ("Cerrajería Central", "puertas", 10, 31, 22, 5),
]
# Proyecto, unidad, código, recinto, rechazos de servicio y otras unidades afectadas.
# Edificio Demo Sur queda con 3 propietarios afectados: el próximo reporte dispara la alerta de 4.
CASOS = [
    (0, 4, "CER-05", "Baño", 0, [5]),
    (0, 6, "PUE-01", "Dormitorio", 3, []),
    (1, 0, "CER-05", "Baño", 0, [1, 2]),
    (1, 3, "PUE-04", "Dormitorio", 1, []),
    (1, 4, "CER-01", "Cocina", 0, []),
    (1, 5, "PUE-02", "Logia", 0, []),
    *[(2, unidad, "PUE-03", "Living-comedor", 0, []) for unidad in range(6)],
    (3, 0, "CER-05", "Baño", 0, [1, 2, 3, 4, 5]),
    *[(4, unidad, "CER-08", "Cocina", 0, []) for unidad in range(6)],
    (5, 0, "PUE-06", "Dormitorio", 0, [1, 2, 3, 4, 5]),
    *[(6, unidad, "CER-04", "Cocina", 0, []) for unidad in range(4)],
]


def _sembrar(bd: Connection) -> None:
    hoy = date.today()
    permisos: list[int] = []
    propietarios: list[list[int]] = []
    for i, (numero, proyecto, direccion, comuna) in enumerate(PROYECTOS):
        permiso = bd.execute(
            """insert into permisos_edificacion (numero, proyecto, direccion, comuna, inmobiliaria,
                   inmobiliaria_rut, recepcion_dom_numero, recepcion_dom_fecha)
               values (%s, %s, %s, %s, 'Inmobiliaria Demo SpA', 'RUT ficticio', %s, %s) returning id""",
            (numero, proyecto, direccion, comuna, f"RD-{100 + i}", hoy - timedelta(days=240 + 30 * i)),
        ).fetchone()["id"]
        permisos.append(permiso)
        filas = bd.execute(
            """insert into propietarios (permiso_id, nombre, rut, contacto, unidad, inscripcion_cbr_fecha)
               select %s, nombre, 'RUT ficticio', 'unidad' || orden || '@ejemplo.cl', unidad, %s
                 from unnest(%s::text[], %s::text[]) with ordinality as t(nombre, unidad, orden)
                order by orden returning id, unidad""",
            (permiso, hoy - timedelta(days=120 + 30 * i), NOMBRES[i:] + NOMBRES[:i], UNIDADES),
        ).fetchall()
        por_unidad = {fila["unidad"]: fila["id"] for fila in filas}
        propietarios.append([por_unidad[unidad] for unidad in UNIDADES])

    subcontratistas: dict[str, list[int]] = {"ceramicas": [], "puertas": []}
    for nombre, especialidad, *cifras in SUBCONTRATISTAS:
        fila = bd.execute(
            """insert into subcontratistas (nombre, especialidad, contacto, capacidad, trabajos_terminados,
                   trabajos_a_tiempo, rechazos)
               values (%s, %s, 'contacto@ejemplo.cl', %s, %s, %s, %s) returning id""",
            (nombre, especialidad, *cifras),
        ).fetchone()
        subcontratistas[especialidad].append(fila["id"])

    for n, (p, unidad, codigo, recinto, rechazos, otras) in enumerate(CASOS):
        tipo = CATALOGO[codigo]
        reporte = hoy - timedelta(days=3 + n)
        plazo = hoy + timedelta(days=5 + n % 10)
        asignado = subcontratistas[tipo.categoria][n % 3]
        falla = bd.execute(
            """insert into fallas (permiso_id, propietario_id, recinto, descripcion, estado, codigo, categoria,
                   riesgo, severidad, analisis_estado, subcontratista_id, rechazos_servicio,
                   requiere_revision_manual, fecha_reporte, plazo_solucion)
               values (%s, %s, %s, 'Caso de ejemplo, sin foto.', 'En reparación', %s, %s, %s, %s, 'no_disponible',
                   %s, %s, %s, %s, %s) returning id""",
            (
                permisos[p], propietarios[p][unidad], recinto, codigo, tipo.categoria, tipo.riesgo,
                SEVERIDAD_POR_RIESGO[tipo.riesgo], asignado, rechazos, rechazos >= 3, reporte, plazo,
            ),
        ).fetchone()["id"]
        bd.execute("update fallas set folio = %s where id = %s", (f"RNC-{reporte:%Y-%m%d}-{falla:03d}", falla))
        bd.execute(
            "insert into fallas_propietarios select %s, unnest(%s::bigint[])",
            (falla, [propietarios[p][u] for u in (unidad, *otras)]),
        )
        bd.execute(
            """insert into propuestas (falla_id, subcontratista_id, estado, puntaje, justificacion, plazo_sugerido)
               values (%s, %s, 'aprobada', 80, 'Asignación de ejemplo.', %s)""",
            (falla, asignado, plazo),
        )
        anotar(bd, falla, "Sistema", "Cargó un caso de ejemplo")
    for permiso in permisos:
        evaluar_alertas(bd, permiso)
    bd.execute("update notificaciones set leida = true, creada_en = now() - interval '1 day'")
    bd.execute("update alertas set creada_en = now() - interval '1 day'")


def preparar(esquema: str, reiniciar: bool = False) -> bool:
    """Devuelve False si el esquema ya existía y no se tocó."""
    nombre = sql.Identifier(esquema)
    with psycopg.connect(config.URL_BD, row_factory=dict_row, prepare_threshold=None) as bd:
        existe = bd.execute("select 1 from pg_namespace where nspname = %s", (esquema,)).fetchone()
        if existe and not reiniciar:
            return False
        if existe:
            bd.execute(sql.SQL("drop schema {} cascade").format(nombre))
        bd.execute(sql.SQL("create schema {}").format(nombre))
        bd.execute(sql.SQL("set search_path to {}").format(nombre))
        bd.execute((config.RAIZ / "sql" / "001_esquema.sql").read_text(encoding="utf-8"))
        _sembrar(bd)
    return True


if __name__ == "__main__":
    creado = preparar(config.ESQUEMA_BD, "--reiniciar" in sys.argv)
    print("Esquema listo." if creado else "El esquema ya existe. Usa --reiniciar para empezar de cero.")
