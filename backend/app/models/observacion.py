from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.recinto import Recinto
    from app.models.usuario import Usuario


class Observacion(Base):
    __tablename__ = "observaciones"
    __table_args__ = (
        Index("ix_observaciones_recinto_estado", "recinto_id", "estado"),
        Index("ix_observaciones_responsable_estado", "responsable_id", "estado"),
        Index("ix_observaciones_plazo_estado", "plazo_limite", "estado"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    recinto_id: Mapped[UUID] = mapped_column(
        ForeignKey("recintos.id", ondelete="RESTRICT"),
        index=True,
    )
    etapa: Mapped[str] = mapped_column(String(32), index=True)
    estado: Mapped[str] = mapped_column(String(32), default="borrador_ia", index=True)
    categoria: Mapped[str | None] = mapped_column(String(120), nullable=True)
    especialidad: Mapped[str | None] = mapped_column(String(48), nullable=True, index=True)
    severidad: Mapped[str | None] = mapped_column(String(16), nullable=True)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    texto_nota: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcripcion_audio: Mapped[str | None] = mapped_column(Text, nullable=True)
    garantia_lguc: Mapped[str | None] = mapped_column(String(32), nullable=True)
    responsable_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    creado_por: Mapped[UUID | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    plazo_limite: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    foto_antes_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    foto_despues_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    audio_nota_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    comparacion_ia: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    duplicado_de_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("observaciones.id", ondelete="SET NULL"),
        nullable=True,
    )
    fecha_asignacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fecha_cierre: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recordatorio_enviado_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    escalada_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    escalada_notificada_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    recinto: Mapped["Recinto"] = relationship(back_populates="observaciones")
    responsable: Mapped["Usuario | None"] = relationship(
        back_populates="observaciones_asignadas",
        foreign_keys=[responsable_id],
    )
    creador: Mapped["Usuario | None"] = relationship(foreign_keys=[creado_por])
    historial: Mapped[list["HistorialObservacion"]] = relationship(
        back_populates="observacion",
        cascade="all, delete-orphan",
        order_by="HistorialObservacion.timestamp",
    )


class HistorialObservacion(Base):
    __tablename__ = "historial_observaciones"
    __table_args__ = (Index("ix_historial_observaciones_id_timestamp", "observacion_id", "timestamp"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    observacion_id: Mapped[UUID] = mapped_column(
        ForeignKey("observaciones.id", ondelete="CASCADE"),
        index=True,
    )
    usuario_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
    )
    accion: Mapped[str] = mapped_column(String(80))
    detalle: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default=text("'{}'"))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    observacion: Mapped[Observacion] = relationship(back_populates="historial")
    usuario: Mapped["Usuario | None"] = relationship(back_populates="historial")
