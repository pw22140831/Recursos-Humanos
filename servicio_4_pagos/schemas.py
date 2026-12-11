from pydantic import BaseModel
from datetime import datetime

class DispersionRequest(BaseModel):
    empleado_id: int
    periodo_id: int
    cuenta_clabe: str
    monto: float
    simular_fallo: bool = False

class DispersionOut(BaseModel):
    id: int
    referencia_spei: str
    empleado_id: int
    periodo_id: int
    cuenta_clabe: str
    monto: float
    estado: str
    motivo: str
    fecha: datetime

    class Config:
        from_attributes = True