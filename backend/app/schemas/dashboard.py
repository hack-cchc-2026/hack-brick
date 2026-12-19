from pydantic import BaseModel


class ContractorLoad(BaseModel):
    nombre: str
    total: int


class DashboardKpis(BaseModel):
    total_observaciones: int
    cumplimiento_sla_pct: float
    tiempo_promedio_cierre_horas: float | None
    departamentos_en_riesgo: int
    departamentos_riesgo: list[str]
    por_etapa: dict[str, int]
    carga_subcontratistas: list[ContractorLoad]
