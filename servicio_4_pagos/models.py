from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from database import Base

class TransaccionDispersion(Base):
    __tablename__ = "transacciones_dispersion"

    id = Column(Integer, primary_key=True, index=True)
    referencia_spei = Column(String, unique=True, index=True)
    empleado_id = Column(Integer)
    periodo_id = Column(Integer)
    cuenta_clabe = Column(String)
    monto = Column(Float)
    estado = Column(String)  # AUTORIZADO | RECHAZADO
    motivo = Column(String)
    fecha = Column(DateTime, default=datetime.utcnow)