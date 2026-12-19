from datetime import datetime, timedelta, timezone
from typing import Iterable

from app.core.config import Settings, get_settings
from app.models.observacion import Observacion
from app.services.state_machine import OPEN_STATES

WARRANTY_BY_SPECIALTY = {
    "pintura": "terminaciones_3a",
    "cerrajeria": "terminaciones_3a",
    "nivelacion": "terminaciones_3a",
    "terminaciones": "terminaciones_3a",
    "instalaciones": "instalaciones_5a",
    "sanitaria_canerias": "instalaciones_5a",
    "estructura": "estructura_10a",
}


def warranty_for(specialty: str) -> str:
    return WARRANTY_BY_SPECIALTY.get(specialty, "terminaciones_3a")


def suggested_deadline_seconds(
    specialty: str,
    severity: str,
    *,
    settings: Settings | None = None,
) -> int:
    config = settings or get_settings()
    if config.demo_mode:
        return config.sla_escalation_seconds if severity == "alta" else config.sla_reminder_seconds * 4
    if specialty in {"instalaciones", "sanitaria_canerias"} and severity == "alta":
        return 24 * 60 * 60
    return 72 * 60 * 60


def reminder_due_at(
    *,
    assigned_at: datetime,
    deadline: datetime | None,
    severity: str | None,
    settings: Settings | None = None,
) -> datetime:
    config = settings or get_settings()
    if config.demo_mode or deadline is None:
        return assigned_at + timedelta(seconds=config.sla_reminder_seconds)
    lead_time = timedelta(hours=12 if severity == "alta" else 24)
    return max(assigned_at, deadline - lead_time)


def is_overdue(observation: Observacion, now: datetime | None = None) -> bool:
    current_time = now or datetime.now(timezone.utc)
    return (
        observation.estado in OPEN_STATES
        and observation.plazo_limite is not None
        and observation.plazo_limite <= current_time
    )


def semaphore_for(
    observations: Iterable[Observacion],
    *,
    now: datetime | None = None,
) -> str:
    items = list(observations)
    if any(
        item.estado == "escalada"
        or (item.severidad == "alta" and is_overdue(item, now))
        for item in items
    ):
        return "rojo"
    if any(item.estado in OPEN_STATES for item in items):
        return "amarillo"
    return "verde"


def due_at(seconds: int, *, now: datetime | None = None) -> datetime:
    return (now or datetime.now(timezone.utc)) + timedelta(seconds=seconds)
