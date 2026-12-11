from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database import Base

class RegistroAuditoria(Base):
    __tablename__ = "auditoria_rh"

    id = Column(Integer, primary_key=True, index=True)
    tipo_evento = Column(String)
    detalle = Column(String)
    referencia = Column(String)
    fecha_registro = Column(DateTime, default=datetime.utcnow)