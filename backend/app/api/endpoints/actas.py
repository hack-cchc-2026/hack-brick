from datetime import datetime, timezone
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.dependencies import AuthenticatedUser, get_current_user
from app.db.session import DbSession
from app.db.storage import StorageService
from app.models.recinto import Departamento, Piso, Recinto
from app.services.acta_generator import generate_acta_pdf
from app.services.audit import client_info, registrar_acceso

router = APIRouter()


@router.get("/{departamento_id}")
async def descargar_acta(
    departamento_id: UUID,
    request: Request,
    session: DbSession,
    user: AuthenticatedUser = Depends(get_current_user),
) -> Response:
    department = await session.scalar(
        select(Departamento)
        .where(Departamento.id == departamento_id)
        .options(
            selectinload(Departamento.piso).selectinload(Piso.edificio),
            selectinload(Departamento.recintos).selectinload(Recinto.observaciones),
        )
    )
    if department is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Departamento no encontrado")

    observations = [
        observation
        for room in department.recintos
        for observation in room.observaciones
    ]
    has_evidence = any(
        observation.foto_antes_path or observation.foto_despues_path
        for observation in observations
    )
    storage = StorageService() if has_evidence else None
    evidence_urls: dict[UUID, tuple[str, str]] = {}
    for observation in observations:
        before = (
            await storage.create_signed_url(path=observation.foto_antes_path)
            if observation.foto_antes_path and storage is not None
            else "Sin evidencia"
        )
        after = (
            await storage.create_signed_url(path=observation.foto_despues_path)
            if observation.foto_despues_path and storage is not None
            else "Sin evidencia"
        )
        evidence_urls[observation.id] = (before, after)
    pdf = generate_acta_pdf(
        edificio=department.piso.edificio.nombre,
        departamento=department.nombre,
        observaciones=observations,
        evidence_urls=evidence_urls,
        fecha=datetime.now(timezone.utc),
    )
    ip, user_agent = client_info(request)
    registrar_acceso(
        session,
        evento="acta_descargada",
        usuario_id=user.id,
        ip=ip,
        user_agent=user_agent,
        detalle={"departamento_id": str(departamento_id), "observaciones": len(observations)},
    )
    await session.commit()
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="acta-{quote(department.nombre.lower().replace(" ", "-"), safe="")}.pdf"'
            )
        },
    )
