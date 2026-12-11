from sqlalchemy import Column, Integer, String, Float, Boolean
from database import Base

class Empleado(Base):
    __tablename__ = "empleados"

    id = Column(Integer, primary_key=True, index=True)
    numero_empleado = Column(String, unique=True, index=True)
    nombre = Column(String)
    puesto = Column(String)
    departamento = Column(String)
    salario_diario = Column(Float)
    dias_asistidos = Column(Integer, default=15)
    cuenta_clabe = Column(String)
    activo = Column(Boolean, default=True)