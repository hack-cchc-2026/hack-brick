import asyncio
import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import selectinload

from app.bot.notifier import notify_contractor, notify_postventa
from app.core.config import Settings, get_settings
from app.models.observacion import Observacion
from app.models.recinto import Recinto
from app.models.usuario import Usuario
from app.services.sla_rules import reminder_due_at
from app.services.state_machine import transition_observation

logger = logging.getLogger(__name__)


async def run_monitor_once(
    session_factory: async_sessionmaker,
    *,
    settings: Settings | None = None,
) -> None:
    config = settings or get_settings()
    now = datetime.now(timezone.utc)
    reminders: list[tuple[UUID, UUID, str]] = []
    escalation_ids: list[UUID] = []

    async with session_factory() as session:
        observations = (
            await session.scalars(
                select(Observacion)
                .where(Observacion.estado.in_(["asignada", "rechazada", "escalada"]))
                .options(
                    selectinload(Observacion.responsable),
                    selectinload(Observacion.recinto).selectinload(Recinto.departamento),
                    selectinload(Observacion.historial),
                )
            )
        ).all()
        recipients = (
            await session.scalars(
                select(Usuario).where(
                    Usuario.rol.in_(["postventa", "administrador"]),
                    Usuario.activo.is_(True),
                    Usuario.telegram_chat_id.is_not(None),
                )
            )
        ).all()
        recipients = list(recipients)

        for observation in observations:
            assigned_at = observation.fecha_asignacion or observation.created_at
            reminder_at = reminder_due_at(
                assigned_at=assigned_at,
                deadline=observation.plazo_limite,
                severity=observation.severidad,
                settings=config,
            )
            if (
                observation.estado in {"asignada", "rechazada"}
                and observation.recordatorio_enviado_at is None
                and now >= reminder_at
                and observation.responsable is not None
            ):
                reminders.append(
                    (
                        observation.id,
                        observation.responsable.id,
                        f"Recordatorio BrickIA: la observación {observation.id} "
                        f"({observation.recinto.nombre}) sigue abierta. "
                        f"Vence: {observation.plazo_limite.isoformat() if observation.plazo_limite else 'sin plazo'}.",
                    )
                )

            if config.demo_mode:
                escalation_at = assigned_at + timedelta(seconds=config.sla_escalation_seconds)
                is_due = (
                    observation.estado in {"asignada", "rechazada"}
                    and now >= escalation_at
                )
            else:
                is_due = (
                    observation.estado in {"asignada", "rechazada"}
                    and observation.plazo_limite is not None
                    and now >= observation.plazo_limite
                )
            if is_due:
                transition_observation(
                    observation,
                    "escalada",
                    user_id=None,
                    action="sla_escalado",
                    detail={"escalada_at": now.isoformat()},
                )
                observation.escalada_at = now
                observation.escalada_notificada_at = None
            if (
                observation.estado == "escalada"
                and observation.escalada_notificada_at is None
            ):
                escalation_ids.append(observation.id)
        await session.commit()

    for observation_id, responsible_id, message in reminders:
        try:
            result = await _notify_responsible(session_factory, responsible_id, message)
        except Exception:
            logger.exception("No se pudo enviar el recordatorio para %s", observation_id)
            continue
        if result == "enviada":
            async with session_factory() as session:
                observation = await session.get(Observacion, observation_id)
                if observation and observation.recordatorio_enviado_at is None:
                    observation.recordatorio_enviado_at = now
                    await session.commit()

    for observation_id in escalation_ids:
        async with session_factory() as session:
            observation = await session.scalar(
                select(Observacion)
                .where(Observacion.id == observation_id)
                .options(
                    selectinload(Observacion.recinto).selectinload(Recinto.departamento)
                )
            )
            if observation is not None:
                try:
                    results = await notify_postventa(recipients, observation)
                except Exception:
                    logger.exception("No se pudo notificar el escalamiento de %s", observation_id)
                    continue
                if not results or any(result != "enviada" for result in results):
                    logger.error("La observación %s fue escalada, pero una alerta no se entregó", observation_id)
                else:
                    observation.escalada_notificada_at = now
                    await session.commit()


async def _notify_responsible(session_factory: async_sessionmaker, user_id: UUID, message: str) -> str:
    async with session_factory() as session:
        responsible = await session.get(Usuario, user_id)
        if responsible is None:
            logger.error("No se encontró el responsable %s para enviar recordatorio", user_id)
            return "destinatario_no_encontrado"
        return await notify_contractor(responsible, message)


async def monitor_sla(
    session_factory: async_sessionmaker,
    *,
    settings: Settings | None = None,
) -> None:
    config = settings or get_settings()
    while True:
        try:
            await run_monitor_once(session_factory, settings=config)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Falló una ejecución del monitor SLA; se reintentará en el siguiente ciclo")
        await asyncio.sleep(config.sla_poll_interval_seconds)
