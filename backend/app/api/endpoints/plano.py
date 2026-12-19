from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import selectinload

from app.core.dependencies import AuthenticatedUser, get_current_user
from app.db.session import DbSession
from app.models.observacion import Observacion
from app.models.recinto import Departamento, Piso, Recinto
from app.schemas.plano import (
    CoordsPlano,
    DepartamentoPlano,
    PlanoResponse,
    RecintoPlano,
)
from app.services.state_machine import OPEN_STATES

router = APIRouter()


@router.get("/{piso_id}", response_model=PlanoResponse)
async def get_plano(
    piso_id: UUID,
    session: DbSession,
    _user: AuthenticatedUser = Depends(get_current_user),
) -> PlanoResponse:
    floor = await session.scalar(
        select(Piso)
        .where(Piso.id == piso_id)
        .options(
            selectinload(Piso.departamentos)
            .selectinload(Departamento.recintos)
        )
    )
    if floor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Piso no encontrado")

    current_time = datetime.now(timezone.utc)
    rooms = [room for department in floor.departamentos for room in department.recintos]
    metrics_by_room: dict[UUID, tuple[int, int, bool]] = {}
    if rooms:
        open_observation = Observacion.estado.in_(OPEN_STATES)
        overdue_observation = and_(
            open_observation,
            Observacion.plazo_limite.is_not(None),
            Observacion.plazo_limite <= current_time,
        )
        red_observation = or_(
            Observacion.estado == "escalada",
            and_(
                Observacion.severidad == "alta",
                overdue_observation,
            ),
        )
        result = await session.execute(
            select(
                Observacion.recinto_id,
                func.count(case((open_observation, 1))).label("abiertas"),
                func.count(case((overdue_observation, 1))).label("vencidas"),
                func.bool_or(red_observation).label("rojo"),
            )
            .where(Observacion.recinto_id.in_([room.id for room in rooms]))
            .group_by(Observacion.recinto_id)
        )
        metrics_by_room = {
            room_id: (open_count, overdue_count, bool(is_red))
            for room_id, open_count, overdue_count, is_red in result.all()
        }

    departments: list[DepartamentoPlano] = []
    for department in floor.departamentos:
        room_schemas: list[RecintoPlano] = []
        department_open = 0
        department_overdue = 0
        department_red = False
        for room in department.recintos:
            open_count, overdue_count, is_red = metrics_by_room.get(room.id, (0, 0, False))
            department_open += open_count
            department_overdue += overdue_count
            department_red = department_red or is_red
            room_schemas.append(
                RecintoPlano(
                    id=room.id,
                    nombre=room.nombre,
                    coords_plano=CoordsPlano(
                        x=room.plano_x,
                        y=room.plano_y,
                        w=room.plano_w,
                        h=room.plano_h,
                    ),
                    semaforo=(
                        "rojo" if is_red else "amarillo" if open_count else "verde"
                    ),
                    observaciones_abiertas=open_count,
                    observaciones_vencidas=overdue_count,
                )
            )
        departments.append(
            DepartamentoPlano(
                id=department.id,
                nombre=department.nombre,
                semaforo=(
                    "rojo" if department_red else "amarillo" if department_open else "verde"
                ),
                observaciones_abiertas=department_open,
                observaciones_vencidas=department_overdue,
                recintos=room_schemas,
            )
        )
    return PlanoResponse(id=floor.id, nombre=floor.nombre, departamentos=departments)
