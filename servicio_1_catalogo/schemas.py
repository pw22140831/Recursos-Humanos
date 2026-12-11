from pydantic import BaseModel

class PeriodoCreate(BaseModel):
    codigo: str
    descripcion: str
    dias_laborables: int = 15
    bono_base: float = 1500.0

class PeriodoOut(BaseModel):
    id: int
    codigo: str
    descripcion: str
    dias_laborables: int
    bono_base: float
    estado: str

    class Config:
        from_attributes = True