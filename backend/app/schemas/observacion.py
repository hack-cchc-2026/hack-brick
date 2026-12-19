from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

EstadoObservacion = Literal[
    "borrador_ia",
    "asignada",
    "pendiente_verificacion",
    "rechazada",
    "cerrada",
    "escalada",
]
EtapaObservacion = Literal["recepcion_interna", "entrega", "postventa"]
SeveridadObservacion = Literal["baja", "media", "alta"]


class ConfirmarAsignacionRequest(BaseModel):
    categoria: str = Field(min_length=1, max_length=120)
    severidad: SeveridadObservacion
    responsable_id: UUID
    plazo_limite_seg: int = Field(gt=0, le=31_536_000)
    descripcion: str = Field(min_length=1, max_length=5000)


class VerificarObservacionRequest(BaseModel):
    aprobado: bool
    comentario: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_comment_for_rejection(self) -> "VerificarObservacionRequest":
        if not self.aprobado and not (self.comentario and self.comentario.strip()):
            raise ValueError("El rechazo debe incluir un comentario.")
        return self


class HistorialItem(BaseModel):
    id: UUID
    usuario_id: UUID | None
    usuario: str | None = None
    accion: str
    detalle: dict[str, Any]
    timestamp: datetime


class ObservacionListItem(BaseModel):
    id: UUID
    recinto_id: UUID
    departamento_id: UUID
    departamento: str
    recinto: str
    etapa: EtapaObservacion
    estado: EstadoObservacion
    categoria: str | None
    especialidad: str | None
    severidad: SeveridadObservacion | None
    descripcion: str | None
    responsable_id: UUID | None
    responsable: str | None = None
    plazo_limite: datetime | None
    garantia_lguc: str | None
    created_at: datetime


class ObservacionesPage(BaseModel):
    items: list[ObservacionListItem]
    total: int
    limit: int
    offset: int


class ObservacionDetail(ObservacionListItem):
    model_config = ConfigDict(from_attributes=True)

    texto_nota: str | None
    transcripcion_audio: str | None
    foto_antes_url: str | None
    foto_despues_url: str | None
    comparacion_ia: dict[str, Any] | None
    duplicado_de_id: UUID | None
    fecha_asignacion: datetime | None
    fecha_cierre: datetime | None
    historial: list[HistorialItem]
