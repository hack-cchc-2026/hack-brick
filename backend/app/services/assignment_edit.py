from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from app.models.observacion import Observacion

EDITABLE_ASSIGNMENT_STATES = frozenset({"asignada", "escalada"})
# Diferencias menores de plazo (por ejemplo, reenviar el mismo valor segundos después)
# no cuentan como cambio real.
PLAZO_TOLERANCE = timedelta(minutes=1)


class AssignmentNotEditableError(ValueError):
    pass


def ensure_assignment_editable(estado: str) -> None:
    if estado not in EDITABLE_ASSIGNMENT_STATES:
        raise AssignmentNotEditableError(
            "Solo se puede reeditar una asignación en estado asignada o escalada; "
            f"estado actual: {estado}"
        )


def assignment_snapshot(observation: Observacion) -> dict[str, Any]:
    return {
        "categoria": observation.categoria,
        "severidad": observation.severidad,
        "responsable_id": str(observation.responsable_id) if observation.responsable_id else None,
        "plazo_limite": observation.plazo_limite.isoformat() if observation.plazo_limite else None,
        "descripcion": observation.descripcion,
    }


def detect_changes(
    observation: Observacion,
    *,
    categoria: str,
    severidad: str,
    responsable_id: UUID,
    descripcion: str,
    nuevo_plazo: datetime,
) -> list[str]:
    changes: list[str] = []
    if observation.categoria != categoria:
        changes.append("categoria")
    if observation.severidad != severidad:
        changes.append("severidad")
    if str(observation.responsable_id) != str(responsable_id):
        changes.append("responsable_id")
    if observation.descripcion != descripcion:
        changes.append("descripcion")
    if observation.plazo_limite is None or abs(nuevo_plazo - observation.plazo_limite) > PLAZO_TOLERANCE:
        changes.append("plazo_limite")
    return changes


def apply_assignment_changes(
    observation: Observacion,
    *,
    categoria: str,
    severidad: str,
    responsable_id: UUID,
    descripcion: str,
    nuevo_plazo: datetime,
    now: datetime,
    cambios: list[str],
) -> None:
    observation.categoria = categoria
    observation.severidad = severidad
    observation.responsable_id = responsable_id
    observation.descripcion = descripcion
    observation.plazo_limite = nuevo_plazo

    if "responsable_id" in cambios:
        # Un nuevo responsable reinicia el recordatorio. Una observación asignada también
        # reinicia el escalamiento; una escalada conserva su estado y su alerta ya enviada.
        observation.fecha_asignacion = now
        observation.recordatorio_enviado_at = None
        if observation.estado == "asignada":
            observation.escalada_at = None
            observation.escalada_notificada_at = None
    elif "plazo_limite" in cambios:
        observation.recordatorio_enviado_at = None
