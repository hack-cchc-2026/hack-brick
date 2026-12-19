from uuid import UUID, uuid4
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.observacion import Observacion


class Edificio(Base):
    __tablename__ = "edificios"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    nombre: Mapped[str] = mapped_column(String(160))
    direccion: Mapped[str] = mapped_column(String(255), default="Direccion simulada")

    pisos: Mapped[list["Piso"]] = relationship(back_populates="edificio", cascade="all, delete-orphan")


class Piso(Base):
    __tablename__ = "pisos"
    __table_args__ = (UniqueConstraint("edificio_id", "numero"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    edificio_id: Mapped[UUID] = mapped_column(ForeignKey("edificios.id", ondelete="CASCADE"), index=True)
    nombre: Mapped[str] = mapped_column(String(80))
    numero: Mapped[int] = mapped_column(Integer)

    edificio: Mapped[Edificio] = relationship(back_populates="pisos")
    departamentos: Mapped[list["Departamento"]] = relationship(
        back_populates="piso",
        cascade="all, delete-orphan",
        order_by="Departamento.nombre",
    )


class Departamento(Base):
    __tablename__ = "departamentos"
    __table_args__ = (UniqueConstraint("piso_id", "nombre"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    piso_id: Mapped[UUID] = mapped_column(ForeignKey("pisos.id", ondelete="CASCADE"), index=True)
    nombre: Mapped[str] = mapped_column(String(80))

    piso: Mapped[Piso] = relationship(back_populates="departamentos")
    recintos: Mapped[list["Recinto"]] = relationship(
        back_populates="departamento",
        cascade="all, delete-orphan",
        order_by="Recinto.nombre",
    )


class Recinto(Base):
    __tablename__ = "recintos"
    __table_args__ = (UniqueConstraint("departamento_id", "nombre"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4, server_default=text("gen_random_uuid()"))
    departamento_id: Mapped[UUID] = mapped_column(
        ForeignKey("departamentos.id", ondelete="CASCADE"),
        index=True,
    )
    nombre: Mapped[str] = mapped_column(String(80))
    plano_x: Mapped[float] = mapped_column(Float)
    plano_y: Mapped[float] = mapped_column(Float)
    plano_w: Mapped[float] = mapped_column(Float)
    plano_h: Mapped[float] = mapped_column(Float)

    departamento: Mapped[Departamento] = relationship(back_populates="recintos")
    observaciones: Mapped[list["Observacion"]] = relationship(back_populates="recinto")
