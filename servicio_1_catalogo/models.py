from sqlalchemy import Column, Integer, String, Float
from database import Base

class PeriodoNomina(Base):
    __tablename__ = "periodos_nomina"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String, unique=True, index=True)
    descripcion = Column(String)
    dias_laborables = Column(Integer, default=15)
    bono_base = Column(Float, default=1500.0)
    estado = Column(String, default="DISPONIBLE")