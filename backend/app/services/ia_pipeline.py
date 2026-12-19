from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.models.observacion import Observacion
from app.models.usuario import Usuario
from app.schemas.ia_analysis import ComparacionIA, IAAnalysisProposal
from app.services.sla_rules import suggested_deadline_seconds, warranty_for
from app.services.state_machine import OPEN_STATES

_CLASSIFICATIONS = (
    (("filtr", "cañer", "caner", "sanitari", "humedad", "flexible"), "Filtración sanitaria", "sanitaria_canerias", "alta"),
    (("estructura", "grieta", "fisura", "viga", "pilar"), "Posible defecto estructural", "estructura", "alta"),
    (("bisagra", "cerradura", "puerta", "cerrojo"), "Ajuste de cerrajería", "cerrajeria", "media"),
    (("nivel", "piso", "desnivel"), "Nivelación de piso", "nivelacion", "media"),
    (("pintura", "muro", "mancha", "retoque"), "Terminación de pintura", "pintura", "media"),
    (("instal", "enchufe", "interruptor", "cable"), "Revisión de instalaciones", "instalaciones", "alta"),
)


class AIProviderNotConfigured(RuntimeError):
    pass


def classify_text(note: str | None) -> tuple[str, str, str, str]:
    normalized = (note or "").casefold()
    for terms, category, specialty, severity in _CLASSIFICATIONS:
        if any(term in normalized for term in terms):
            return category, specialty, severity, note.strip() if note else category
    if normalized.strip():
        return "Defecto de terminación", "terminaciones", "media", note.strip()
    return (
        "Defecto por clasificar",
        "terminaciones",
        "media",
        "Hallazgo visual pendiente de clasificación por el inspector.",
    )


async def analyze_observation(
    session: AsyncSession,
    *,
    recinto_id: UUID,
    texto_nota: str | None,
    audio_attached: bool,
    settings: Settings | None = None,
) -> IAAnalysisProposal:
    config = settings or get_settings()
    if not config.use_mock_ai:
        raise AIProviderNotConfigured(
            "USE_MOCK_AI=false, pero no hay un proveedor de IA configurado. "
            "No se inventó un resultado."
        )

    category, specialty, severity, description = classify_text(texto_nota)
    duplicate = await session.scalar(
        select(Observacion)
        .where(
            Observacion.recinto_id == recinto_id,
            Observacion.estado.in_(OPEN_STATES),
        )
        .order_by(Observacion.created_at.desc())
        .limit(1)
    )

    accepted_specialties = {
        "sanitaria_canerias": {"sanitaria_canerias", "instalaciones"},
        "instalaciones": {"instalaciones", "sanitaria_canerias"},
        "terminaciones": {"terminaciones", "pintura", "cerrajeria", "nivelacion"},
    }.get(specialty, {specialty})
    responsible = await session.scalar(
        select(Usuario)
        .where(
            Usuario.rol == "subcontratista",
            Usuario.activo.is_(True),
            Usuario.especialidad.in_(accepted_specialties),
        )
        .order_by(Usuario.nombre)
        .limit(1)
    )
    audio_note = (
        "Audio adjunto; transcripción no disponible en modo mock."
        if audio_attached and not texto_nota
        else None
    )
    return IAAnalysisProposal(
        categoria=category,
        especialidad=specialty,
        severidad=severity,
        descripcion=description,
        responsable_sugerido_id=responsible.id if responsible else None,
        responsable_sugerido=responsible.nombre if responsible else None,
        plazo_sugerido_seg=suggested_deadline_seconds(specialty, severity, settings=config),
        garantia_lguc=warranty_for(specialty),
        duplicado_de_id=duplicate.id if duplicate else None,
        nota_transcripcion=audio_note,
        modo="mock",
    )


def compare_evidence(*, has_before: bool, has_after: bool) -> ComparacionIA:
    if not has_before or not has_after:
        return ComparacionIA(
            resumen="No fue posible comparar ambas evidencias. Revisión lado a lado requerida.",
            confianza=None,
        )
    return ComparacionIA(
        resumen=(
            "Evidencia recibida. El análisis automático no determina el cierre; "
            "el inspector debe comparar las imágenes y aprobar o rechazar."
        ),
        confianza=None,
    )
