from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.models.observacion import HistorialObservacion, Observacion

OPEN_STATES = frozenset(
    {
        "borrador_ia",
        "asignada",
        "pendiente_verificacion",
        "rechazada",
        "escalada",
    }
)

_ALLOWED_TRANSITIONS = {
    "borrador_ia": {"asignada"},
    "asignada": {"pendiente_verificacion", "escalada"},
    "pendiente_verificacion": {"cerrada", "rechazada"},
    "rechazada": {"asignada", "pendiente_verificacion", "escalada"},
    "escalada": {"pendiente_verificacion"},
    "cerrada": set(),
}


class InvalidTransitionError(ValueError):
    pass


def transition_observation(
    observation: Observacion,
    new_state: str,
    *,
    user_id: UUID | None,
    action: str,
    detail: dict[str, Any] | None = None,
) -> None:
    if new_state == "cerrada" and user_id is None:
        raise InvalidTransitionError("El cierre requiere aprobación explícita de un usuario.")
    allowed = _ALLOWED_TRANSITIONS.get(observation.estado, set())
    if new_state not in allowed:
        raise InvalidTransitionError(
            f"No se permite la transición {observation.estado} -> {new_state}"
        )
    old_state = observation.estado
    observation.estado = new_state
    observation.updated_at = datetime.now(timezone.utc)
    if new_state == "cerrada":
        observation.fecha_cierre = datetime.now(timezone.utc)
    elif old_state == "pendiente_verificacion" and new_state == "rechazada":
        observation.fecha_cierre = None

    history_detail: dict[str, Any] = {
        "estado_anterior": old_state,
        "estado_nuevo": new_state,
    }
    if detail:
        history_detail.update(detail)
    observation.historial.append(
        HistorialObservacion(
            usuario_id=user_id,
            accion=action,
            detalle=history_detail,
        )
    )


def record_manual_edit(
    observation: Observacion,
    *,
    user_id: UUID,
    before: dict[str, Any],
    after: dict[str, Any],
) -> None:
    observation.historial.append(
        HistorialObservacion(
            usuario_id=user_id,
            accion="clasificacion_o_plazo_editado",
            detalle={"antes": before, "despues": after},
        )
    )
