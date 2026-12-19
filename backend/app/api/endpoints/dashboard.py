from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import and_, case, func, or_, select

from app.core.dependencies import AuthenticatedUser, require_roles
from app.core.security import UserRole
from app.db.session import DbSession
from app.models.observacion import Observacion
from app.models.recinto import Departamento, Recinto
from app.models.usuario import Usuario
from app.schemas.dashboard import ContractorLoad, DashboardKpis
from app.services.state_machine import OPEN_STATES

router = APIRouter()


@router.get("/kpis", response_model=DashboardKpis)
async def dashboard_kpis(
    session: DbSession,
    _user: AuthenticatedUser = Depends(
        require_roles(UserRole.ADMINISTRADOR, UserRole.POSTVENTA, UserRole.INSPECTOR)
    ),
) -> DashboardKpis:
    now = datetime.now(timezone.utc)
    open_states = tuple(OPEN_STATES)
    active_before_deadline = and_(
        Observacion.estado.in_(open_states),
        Observacion.estado != "escalada",
        Observacion.plazo_limite > now,
    )
    closed_on_time = and_(
        Observacion.estado == "cerrada",
        Observacion.fecha_cierre.is_not(None),
        Observacion.plazo_limite.is_not(None),
        Observacion.fecha_cierre <= Observacion.plazo_limite,
    )
    total, with_deadline, compliant, average_hours = (
        await session.execute(
            select(
                func.count(Observacion.id),
                func.count(case((Observacion.plazo_limite.is_not(None), 1))),
                func.count(
                    case((
                        and_(
                            Observacion.plazo_limite.is_not(None),
                            or_(closed_on_time, active_before_deadline),
                        ),
                        1,
                    ))
                ),
                func.avg(
                    case((
                        and_(
                            Observacion.estado == "cerrada",
                            Observacion.fecha_cierre.is_not(None),
                            Observacion.fecha_asignacion.is_not(None),
                        ),
                        func.extract(
                            "epoch",
                            Observacion.fecha_cierre - Observacion.fecha_asignacion,
                        ) / 3600.0,
                    ))
                ),
            )
        )
    ).one()

    red_condition = or_(
        Observacion.estado == "escalada",
        and_(
            Observacion.estado.in_(open_states),
            Observacion.severidad == "alta",
            Observacion.plazo_limite.is_not(None),
            Observacion.plazo_limite <= now,
        ),
    )
    risk_rows = await session.execute(
        select(Departamento.nombre, func.bool_or(red_condition))
        .join(Recinto, Recinto.departamento_id == Departamento.id)
        .join(Observacion, Observacion.recinto_id == Recinto.id)
        .group_by(Departamento.id, Departamento.nombre)
    )
    at_risk = sorted(name for name, is_red in risk_rows.all() if is_red)

    stage_rows = await session.execute(
        select(Observacion.etapa, func.count(Observacion.id)).group_by(Observacion.etapa)
    )
    stage_counts = dict(stage_rows.all())

    contractor_rows = await session.execute(
        select(Usuario.nombre, func.count(Observacion.id))
        .join(Observacion, Observacion.responsable_id == Usuario.id)
        .where(Observacion.estado.in_(open_states))
        .group_by(Usuario.id, Usuario.nombre)
        .order_by(Usuario.nombre)
    )
    return DashboardKpis(
        total_observaciones=total,
        cumplimiento_sla_pct=round(100 * compliant / with_deadline, 1) if with_deadline else 100.0,
        tiempo_promedio_cierre_horas=round(float(average_hours), 2) if average_hours is not None else None,
        departamentos_en_riesgo=len(at_risk),
        departamentos_riesgo=at_risk,
        por_etapa=stage_counts,
        carga_subcontratistas=[
            ContractorLoad(nombre=name, total=count)
            for name, count in contractor_rows.all()
        ],
    )
