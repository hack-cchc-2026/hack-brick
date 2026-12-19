from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.dependencies import AuthenticatedUser, get_current_user, require_roles
from app.core.security import UserRole
from app.db.session import DbSession
from app.db.storage import StorageService
from app.models.observacion import HistorialObservacion, Observacion
from app.models.recinto import Departamento, Recinto
from app.models.usuario import Usuario
from app.schemas.ia_analysis import IAAnalysisCreated
from app.schemas.observacion import (
    ConfirmarAsignacionRequest,
    EtapaObservacion,
    EstadoObservacion,
    ObservacionDetail,
    ObservacionesPage,
    VerificarObservacionRequest,
)
from app.services.ia_pipeline import (
    AIProviderNotConfigured,
    analyze_observation,
    compare_evidence,
)
from app.services.assignment_edit import (
    AssignmentNotEditableError,
    apply_assignment_changes,
    assignment_snapshot,
    detect_changes,
    ensure_assignment_editable,
)
from app.services.audit import client_info, registrar_acceso
from app.services.sla_rules import due_at, suggested_deadline_seconds, warranty_for
from app.services.state_machine import (
    InvalidTransitionError,
    record_manual_edit,
    transition_observation,
)
from app.bot.notifier import notify_assignment, notify_contractor
from app.api.endpoints._helpers import observation_detail, observation_list_item

router = APIRouter()


async def _read_image(upload: UploadFile) -> bytes:
    if upload.content_type not in {
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/heic",
        "image/heif",
    }:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Solo se permiten imágenes JPEG, PNG, WebP o HEIC",
        )
    maximum = get_settings().max_upload_size_bytes
    content = await upload.read(maximum + 1)
    if len(content) > maximum:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"El archivo supera el límite de {maximum} bytes",
        )
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El archivo está vacío")
    return content


async def _read_audio(upload: UploadFile) -> bytes:
    allowed = {"audio/webm", "audio/ogg", "audio/mpeg", "audio/mp4", "audio/wav"}
    if (upload.content_type or "").split(";", maxsplit=1)[0].strip() not in allowed:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Formato de audio no compatible",
        )
    maximum = get_settings().max_upload_size_bytes
    content = await upload.read(maximum + 1)
    if len(content) > maximum:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"El archivo supera el límite de {maximum} bytes",
        )
    return content


async def _get_observation(session: DbSession, observation_id: UUID) -> Observacion:
    observation = await session.scalar(
        select(Observacion)
        .where(Observacion.id == observation_id)
        .options(
            selectinload(Observacion.recinto).selectinload(Recinto.departamento),
            selectinload(Observacion.responsable),
            selectinload(Observacion.historial).selectinload(HistorialObservacion.usuario),
        )
    )
    if observation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Observación no encontrada")
    return observation


def _storage() -> StorageService:
    return StorageService()


@router.post("/analizar", response_model=IAAnalysisCreated, status_code=status.HTTP_201_CREATED)
async def analizar_observacion(
    session: DbSession,
    recinto_id: UUID = Form(...),
    etapa: EtapaObservacion = Form(...),
    foto_antes: UploadFile = File(...),
    audio_nota: UploadFile | None = File(default=None),
    texto_nota: str | None = Form(default=None, max_length=5000),
    user: AuthenticatedUser = Depends(require_roles(UserRole.INSPECTOR, UserRole.ADMINISTRADOR)),
) -> IAAnalysisCreated:
    if etapa != "postventa":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="BrickIA está configurado exclusivamente para la etapa de postventa",
        )
    room = await session.get(Recinto, recinto_id)
    if room is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recinto no encontrado")

    before_bytes = await _read_image(foto_antes)
    audio_bytes = await _read_audio(audio_nota) if audio_nota else None
    try:
        proposal = await analyze_observation(
            session,
            recinto_id=recinto_id,
            texto_nota=texto_nota,
            audio_attached=audio_bytes is not None,
        )
    except AIProviderNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    storage = _storage()
    before_path = f"observaciones/{uuid4()}/antes{PurePosixPath(foto_antes.filename or 'foto.jpg').suffix.lower() or '.jpg'}"
    await storage.upload_bytes(
        path=before_path,
        content=before_bytes,
        content_type=foto_antes.content_type or "image/jpeg",
    )
    before_url = await storage.create_signed_url(path=before_path)
    audio_path = None
    if audio_bytes is not None and audio_nota is not None:
        suffix = PurePosixPath(audio_nota.filename or "nota.webm").suffix.lower() or ".webm"
        audio_path = f"observaciones/{uuid4()}/nota{suffix}"
        await storage.upload_bytes(
            path=audio_path,
            content=audio_bytes,
            content_type=audio_nota.content_type or "audio/webm",
        )
    observation = Observacion(
        recinto_id=recinto_id,
        etapa=etapa,
        estado="borrador_ia",
        categoria=proposal.categoria,
        especialidad=proposal.especialidad,
        severidad=proposal.severidad,
        descripcion=proposal.descripcion,
        texto_nota=texto_nota,
        transcripcion_audio=proposal.nota_transcripcion,
        garantia_lguc=proposal.garantia_lguc,
        responsable_id=proposal.responsable_sugerido_id,
        creado_por=user.id,
        plazo_limite=due_at(proposal.plazo_sugerido_seg),
        foto_antes_path=before_path,
        audio_nota_path=audio_path,
        duplicado_de_id=proposal.duplicado_de_id,
    )
    observation.historial.append(
        HistorialObservacion(
            usuario_id=user.id,
            accion="propuesta_ia_creada",
            detalle={
                "categoria": proposal.categoria,
                "especialidad": proposal.especialidad,
                "severidad": proposal.severidad,
                "plazo_sugerido_seg": proposal.plazo_sugerido_seg,
            },
        )
    )
    session.add(observation)
    await session.commit()
    await session.refresh(observation)
    return IAAnalysisCreated(
        **proposal.model_dump(),
        id=observation.id,
        recinto_id=room.id,
        departamento_id=room.departamento_id,
        departamento=(await session.scalar(
            select(Departamento.nombre).where(Departamento.id == room.departamento_id)
        )),
        recinto=room.nombre,
        etapa="postventa",
        estado="borrador_ia",
        responsable_id=proposal.responsable_sugerido_id,
        responsable=proposal.responsable_sugerido,
        plazo_limite=observation.plazo_limite,
        created_at=observation.created_at,
        foto_antes_url=before_url,
    )


@router.get("", response_model=ObservacionesPage)
async def listar_observaciones(
    session: DbSession,
    estado: EstadoObservacion | None = Query(default=None),
    departamento: str | None = Query(default=None),
    especialidad: str | None = Query(default=None),
    etapa: EtapaObservacion | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _user: AuthenticatedUser = Depends(get_current_user),
) -> ObservacionesPage:
    filters = []
    if estado:
        filters.append(Observacion.estado == estado)
    if especialidad:
        filters.append(Observacion.especialidad == especialidad)
    if etapa:
        filters.append(Observacion.etapa == etapa)
    if departamento:
        filters.append(Recinto.departamento.has(Departamento.nombre == departamento))

    base = select(Observacion).join(Observacion.recinto).where(*filters)
    total = await session.scalar(select(func.count()).select_from(base.subquery()))
    observations = (
        await session.scalars(
            base.options(
                selectinload(Observacion.recinto).selectinload(Recinto.departamento),
                selectinload(Observacion.responsable),
            )
            .order_by(Observacion.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()
    return ObservacionesPage(
        items=[observation_list_item(item) for item in observations],
        total=total or 0,
        limit=limit,
        offset=offset,
    )


@router.get("/{observation_id}", response_model=ObservacionDetail)
async def obtener_observacion(
    observation_id: UUID,
    request: Request,
    session: DbSession,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ObservacionDetail:
    observation = await _get_observation(session, observation_id)
    detail = await observation_detail(observation, signed_url_factory=_storage().create_signed_url)
    if observation.foto_antes_path or observation.foto_despues_path:
        # Cada entrega de URLs firmadas de evidencia queda auditada.
        ip, user_agent = client_info(request)
        registrar_acceso(
            session,
            evento="evidencia_consultada",
            usuario_id=user.id,
            ip=ip,
            user_agent=user_agent,
            detalle={"observacion_id": str(observation.id)},
        )
        await session.commit()
    return ObservacionDetail.model_validate(detail)


@router.patch("/{observation_id}/confirmar-asignacion")
async def confirmar_asignacion(
    observation_id: UUID,
    payload: ConfirmarAsignacionRequest,
    session: DbSession,
    user: AuthenticatedUser = Depends(require_roles(UserRole.INSPECTOR)),
) -> dict[str, str | UUID | None]:
    observation = await _get_observation(session, observation_id)
    responsible = await session.get(Usuario, payload.responsable_id)
    if responsible is None or not responsible.activo or responsible.rol != "subcontratista":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El responsable debe ser un subcontratista activo",
        )
    before = {
        "categoria": observation.categoria,
        "severidad": observation.severidad,
        "responsable_id": str(observation.responsable_id) if observation.responsable_id else None,
        "plazo_limite": observation.plazo_limite.isoformat() if observation.plazo_limite else None,
        "descripcion": observation.descripcion,
    }
    after = {
        "categoria": payload.categoria,
        "severidad": payload.severidad,
        "responsable_id": str(payload.responsable_id),
        "plazo_limite_seg": payload.plazo_limite_seg,
        "descripcion": payload.descripcion,
    }
    suggested_deadline = next(
        (
            history.detalle.get("plazo_sugerido_seg")
            for history in observation.historial
            if history.accion == "propuesta_ia_creada"
        ),
        None,
    )
    manually_changed = any((
        before["categoria"] != payload.categoria,
        before["severidad"] != payload.severidad,
        before["responsable_id"] != str(payload.responsable_id),
        before["descripcion"] != payload.descripcion,
        suggested_deadline is not None
        and suggested_deadline != payload.plazo_limite_seg,
    ))
    if manually_changed:
        record_manual_edit(observation, user_id=user.id, before=before, after=after)
    try:
        transition_observation(
            observation,
            "asignada",
            user_id=user.id,
            action="asignacion_confirmada",
            detail={"responsable_id": str(responsible.id)},
        )
    except InvalidTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    observation.categoria = payload.categoria
    observation.severidad = payload.severidad
    observation.responsable_id = responsible.id
    observation.plazo_limite = due_at(payload.plazo_limite_seg)
    observation.descripcion = payload.descripcion
    observation.garantia_lguc = warranty_for(observation.especialidad or "terminaciones")
    observation.fecha_asignacion = datetime.now(timezone.utc)
    observation.recordatorio_enviado_at = None
    observation.escalada_at = None
    observation.escalada_notificada_at = None
    await session.commit()

    notification_status = await notify_assignment(
        responsible,
        observation,
        signed_url_factory=_storage().create_signed_url,
    )
    return {
        "id": observation.id,
        "estado": observation.estado,
        "notificacion": notification_status,
    }


@router.patch("/{observation_id}/editar-asignacion")
async def editar_asignacion(
    observation_id: UUID,
    payload: ConfirmarAsignacionRequest,
    session: DbSession,
    user: AuthenticatedUser = Depends(require_roles(UserRole.INSPECTOR)),
) -> dict[str, Any]:
    observation = await _get_observation(session, observation_id)
    try:
        ensure_assignment_editable(observation.estado)
    except AssignmentNotEditableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    responsible = await session.get(Usuario, payload.responsable_id)
    if responsible is None or not responsible.activo or responsible.rol != "subcontratista":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El responsable debe ser un subcontratista activo",
        )

    now = datetime.now(timezone.utc)
    nuevo_plazo = due_at(payload.plazo_limite_seg, now=now)
    cambios = detect_changes(
        observation,
        categoria=payload.categoria,
        severidad=payload.severidad,
        responsable_id=responsible.id,
        descripcion=payload.descripcion,
        nuevo_plazo=nuevo_plazo,
    )
    if not cambios:
        return {"id": observation.id, "estado": observation.estado, "cambios": [], "notificacion": "no_requerida"}

    previous_responsible = observation.responsable
    before = assignment_snapshot(observation)
    after = {
        "categoria": payload.categoria,
        "severidad": payload.severidad,
        "responsable_id": str(responsible.id),
        "plazo_limite": nuevo_plazo.isoformat(),
        "descripcion": payload.descripcion,
    }
    record_manual_edit(observation, user_id=user.id, before=before, after=after)
    apply_assignment_changes(
        observation,
        categoria=payload.categoria,
        severidad=payload.severidad,
        responsable_id=responsible.id,
        descripcion=payload.descripcion,
        nuevo_plazo=nuevo_plazo,
        now=now,
        cambios=cambios,
    )
    await session.commit()

    if (
        previous_responsible is not None
        and previous_responsible.id != responsible.id
        and previous_responsible.telegram_chat_id
    ):
        await notify_contractor(
            previous_responsible,
            f"La observación {observation.id} fue reasignada a otro responsable. No requiere acción tuya.",
        )
    if "responsable_id" in cambios:
        notification_status = await notify_assignment(
            responsible,
            observation,
            signed_url_factory=_storage().create_signed_url,
        )
    else:
        notification_status = await notify_contractor(
            responsible,
            f"Se actualizó la observación {observation.id} ({observation.recinto.nombre}). "
            f"Nuevo vencimiento: {nuevo_plazo.isoformat()}.",
        )
    return {
        "id": observation.id,
        "estado": observation.estado,
        "cambios": cambios,
        "notificacion": notification_status,
    }


@router.patch("/{observation_id}/verificar")
async def verificar_observacion(
    observation_id: UUID,
    payload: VerificarObservacionRequest,
    session: DbSession,
    user: AuthenticatedUser = Depends(require_roles(UserRole.INSPECTOR)),
) -> dict[str, str | UUID]:
    observation = await _get_observation(session, observation_id)
    new_state = "cerrada" if payload.aprobado else "rechazada"
    try:
        transition_observation(
            observation,
            new_state,
            user_id=user.id,
            action="evidencia_aprobada" if payload.aprobado else "evidencia_rechazada",
            detail={"comentario": payload.comentario},
        )
    except InvalidTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if not payload.aprobado:
        retry_seconds = suggested_deadline_seconds(
            observation.especialidad or "terminaciones",
            observation.severidad or "media",
        )
        observation.fecha_asignacion = datetime.now(timezone.utc)
        observation.plazo_limite = due_at(retry_seconds)
        observation.recordatorio_enviado_at = None
        observation.escalada_at = None
        observation.escalada_notificada_at = None
    await session.commit()
    notification_status = "no_requerida"
    if not payload.aprobado and observation.responsable is not None:
        notification_status = await notify_contractor(
            observation.responsable,
            f"La evidencia de la observación {observation.id} fue rechazada. "
            f"Comentario del inspector: {payload.comentario} "
            f"Nuevo plazo: {observation.plazo_limite.isoformat() if observation.plazo_limite else 'por definir'}.",
        )
    return {"id": observation.id, "estado": observation.estado, "notificacion": notification_status}


@router.post("/{observation_id}/evidencia-despues")
async def cargar_evidencia_despues(
    session: DbSession,
    observation_id: UUID,
    foto_despues: UploadFile = File(...),
    user: AuthenticatedUser = Depends(
        require_roles(UserRole.ADMINISTRADOR, UserRole.INSPECTOR, UserRole.POSTVENTA)
    ),
) -> dict[str, str | UUID | dict]:
    observation = await _get_observation(session, observation_id)
    if observation.estado not in {"asignada", "rechazada", "escalada"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La observación no está asignada y no acepta evidencia",
        )
    image = await _read_image(foto_despues)
    path = f"observaciones/{observation.id}/despues-{uuid4()}{PurePosixPath(foto_despues.filename or 'foto.jpg').suffix.lower() or '.jpg'}"
    await _storage().upload_bytes(
        path=path,
        content=image,
        content_type=foto_despues.content_type or "image/jpeg",
    )
    comparison = compare_evidence(
        has_before=bool(observation.foto_antes_path),
        has_after=True,
    ).model_dump()
    transition_observation(
        observation,
        "pendiente_verificacion",
        user_id=user.id,
        action="evidencia_despues_recibida",
        detail={"comparacion_ia": comparison},
    )
    observation.foto_despues_path = path
    observation.comparacion_ia = comparison
    await session.commit()
    return {
        "id": observation.id,
        "estado": observation.estado,
        "comparacion_ia": comparison,
    }
