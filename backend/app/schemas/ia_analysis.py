from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class IAAnalysisProposal(BaseModel):
    categoria: str
    especialidad: str
    severidad: str
    descripcion: str
    responsable_sugerido_id: UUID | None = None
    responsable_sugerido: str | None = None
    plazo_sugerido_seg: int
    garantia_lguc: str
    duplicado_de_id: UUID | None = None
    nota_transcripcion: str | None = None
    modo: str = "mock"


class IAAnalysisCreated(IAAnalysisProposal):
    id: UUID
    recinto_id: UUID
    departamento_id: UUID
    departamento: str
    recinto: str
    etapa: Literal["postventa"]
    estado: Literal["borrador_ia"] = "borrador_ia"
    responsable_id: UUID | None = None
    responsable: str | None = None
    plazo_limite: datetime | None
    created_at: datetime
    foto_antes_url: str | None


class ComparacionIA(BaseModel):
    resumen: str
    confianza: float | None = None
    requiere_revision_humana: bool = True
