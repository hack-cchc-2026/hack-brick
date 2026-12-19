from collections.abc import Awaitable, Callable
from typing import Any

from app.models.observacion import Observacion


def observation_list_item(observation: Observacion) -> dict[str, Any]:
    recinto = observation.recinto
    department = recinto.departamento
    return {
        "id": observation.id,
        "recinto_id": observation.recinto_id,
        "departamento_id": department.id,
        "departamento": department.nombre,
        "recinto": recinto.nombre,
        "etapa": observation.etapa,
        "estado": observation.estado,
        "categoria": observation.categoria,
        "especialidad": observation.especialidad,
        "severidad": observation.severidad,
        "descripcion": observation.descripcion,
        "responsable_id": observation.responsable_id,
        "responsable": observation.responsable.nombre if observation.responsable else None,
        "plazo_limite": observation.plazo_limite,
        "garantia_lguc": observation.garantia_lguc,
        "created_at": observation.created_at,
    }


async def observation_detail(
    observation: Observacion,
    *,
    signed_url_factory: Callable[..., Awaitable[str]],
) -> dict[str, Any]:
    item = observation_list_item(observation)
    item.update({
        "texto_nota": observation.texto_nota,
        "transcripcion_audio": observation.transcripcion_audio,
        "foto_antes_url": (
            await signed_url_factory(path=observation.foto_antes_path)
            if observation.foto_antes_path
            else None
        ),
        "foto_despues_url": (
            await signed_url_factory(path=observation.foto_despues_path)
            if observation.foto_despues_path
            else None
        ),
        "comparacion_ia": observation.comparacion_ia,
        "duplicado_de_id": observation.duplicado_de_id,
        "fecha_asignacion": observation.fecha_asignacion,
        "fecha_cierre": observation.fecha_cierre,
        "historial": [
            {
                "id": history.id,
                "usuario_id": history.usuario_id,
                "usuario": history.usuario.nombre if history.usuario else None,
                "accion": history.accion,
                "detalle": history.detalle,
                "timestamp": history.timestamp,
            }
            for history in observation.historial
        ],
    })
    return item
