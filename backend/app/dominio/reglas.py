"""Reglas de estados, plazos, alertas y garantía. Sin base de datos ni red."""
from datetime import date, timedelta

from app.errores import ErrorNegocio, EstadoInvalido

DETECTADO = "Detectado"
MAS_EVIDENCIA = "Requiere más evidencia"
DIAGNOSTICO = "En diagnóstico"
REPARACION = "En reparación"
CERRADO = "Cerrado conforme"

DIAS_POR_SEVERIDAD = {"critica": 1, "alta": 7, "media": 15, "estetica": 30}
SEVERIDADES = {
    "critica": "Crítica (24 horas)",
    "alta": "Alta (7 días)",
    "media": "Media (15 días)",
    "estetica": "Estética (30 días)",
}
SEVERIDAD_POR_RIESGO = {"alto": "alta", "medio": "media", "bajo": "estetica"}
UMBRALES_ALERTA = (4, 6)
RECHAZOS_PARA_REVISION = 3
ANIOS_GARANTIA_TERMINACIONES = 3


def exigir_estado(actual: str, *permitidos: str) -> None:
    if actual not in permitidos:
        raise EstadoInvalido(f"El caso está en «{actual}» y no permite esta acción.")


def exigir_motivo(motivo: str | None) -> str:
    limpio = (motivo or "").strip()
    if not limpio:
        raise ErrorNegocio("Escribe el motivo del rechazo.")
    return limpio


def plazo_sugerido(severidad: str, hoy: date) -> date:
    return hoy + timedelta(days=DIAS_POR_SEVERIDAD[severidad])


def validar_plazo(plazo: date, hoy: date) -> date:
    if plazo < hoy:
        raise ErrorNegocio("El plazo no puede ser anterior a hoy.")
    return plazo


def umbrales_alcanzados(propietarios: int) -> list[int]:
    return [umbral for umbral in UMBRALES_ALERTA if propietarios >= umbral]


def requiere_revision(rechazos_servicio: int) -> bool:
    return rechazos_servicio >= RECHAZOS_PARA_REVISION


def vencimiento_garantia(inscripcion_cbr: date) -> date:
    """Terminaciones: 3 años desde la inscripción en el Conservador de Bienes Raíces."""
    anio = inscripcion_cbr.year + ANIOS_GARANTIA_TERMINACIONES
    try:
        return inscripcion_cbr.replace(year=anio)
    except ValueError:  # 29 de febrero
        return inscripcion_cbr.replace(year=anio, day=28)
