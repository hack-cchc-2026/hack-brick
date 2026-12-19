from uuid import UUID

from pydantic import BaseModel


class CoordsPlano(BaseModel):
    x: float
    y: float
    w: float
    h: float


class RecintoPlano(BaseModel):
    id: UUID
    nombre: str
    coords_plano: CoordsPlano
    semaforo: str
    observaciones_abiertas: int
    observaciones_vencidas: int


class DepartamentoPlano(BaseModel):
    id: UUID
    nombre: str
    semaforo: str
    observaciones_abiertas: int
    observaciones_vencidas: int
    recintos: list[RecintoPlano]


class PlanoResponse(BaseModel):
    id: UUID
    nombre: str
    departamentos: list[DepartamentoPlano]
