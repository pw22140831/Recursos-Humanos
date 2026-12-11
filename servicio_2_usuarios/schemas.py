from pydantic import BaseModel

class EmpleadoCreate(BaseModel):
    numero_empleado: str
    nombre: str
    puesto: str
    departamento: str
    salario_diario: float
    dias_asistidos: int = 15
    cuenta_clabe: str

class EmpleadoOut(BaseModel):
    id: int
    numero_empleado: str
    nombre: str
    puesto: str
    departamento: str
    salario_diario: float
    dias_asistidos: int
    cuenta_clabe: str
    activo: bool

    class Config:
        from_attributes = True