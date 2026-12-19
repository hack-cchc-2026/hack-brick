from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.observacion import HistorialObservacion, Observacion


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nombre: Mapped[str] = mapped_column(String(160))
    rol: Mapped[str] = mapped_column(String(32), index=True)
    especialidad: Mapped[str | None] = mapped_column(String(48), nullable=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    # Solo se guarda el HMAC del código de vinculación, nunca el código en texto plano.
    codigo_vinculacion_hash: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    codigo_vinculacion_expira_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("TRUE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    observaciones_asignadas: Mapped[list["Observacion"]] = relationship(
        back_populates="responsable",
        foreign_keys="Observacion.responsable_id",
    )
    historial: Mapped[list["HistorialObservacion"]] = relationship(back_populates="usuario")
