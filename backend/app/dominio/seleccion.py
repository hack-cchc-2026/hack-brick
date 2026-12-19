"""Elección del subcontratista con reglas explicables."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Candidato:
    id: int
    nombre: str
    capacidad: int
    casos_activos: int
    trabajos_terminados: int
    trabajos_a_tiempo: int
    rechazos: int


@dataclass(frozen=True)
class Recomendacion:
    candidato: Candidato
    puntaje: int
    justificacion: str


def evaluar(candidato: Candidato) -> Recomendacion:
    """50 % cumplimiento de plazos, 30 % servicios sin rechazo y 20 % capacidad libre."""
    total = candidato.trabajos_terminados
    # Sin historial se asume un punto medio, para no premiar ni castigar a quien recién empieza.
    a_tiempo = candidato.trabajos_a_tiempo / total if total else 0.5
    sin_rechazo = max(0.0, 1 - candidato.rechazos / total) if total else 0.5
    libre = max(0.0, 1 - candidato.casos_activos / candidato.capacidad)
    puntaje = round(100 * (0.5 * a_tiempo + 0.3 * sin_rechazo + 0.2 * libre))
    historial = (
        f"Cumplió el plazo en {candidato.trabajos_a_tiempo} de {total} trabajos, "
        f"registra {candidato.rechazos} {'rechazo' if candidato.rechazos == 1 else 'rechazos'}"
        if total
        else "Aún no tiene trabajos terminados"
    )
    cupos = f"{candidato.casos_activos} de {candidato.capacidad} cupos ocupados"
    return Recomendacion(candidato, puntaje, f"{historial} y tiene {cupos}.")


def recomendar(candidatos: list[Candidato], descartados: set[int]) -> Recomendacion | None:
    """Devuelve el mejor candidato no descartado, o None si no queda ninguno."""
    evaluados = [evaluar(c) for c in candidatos if c.id not in descartados]
    return min(evaluados, key=lambda r: (-r.puntaje, r.candidato.id), default=None)
