from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from database import Base

class ReciboNomina(Base):
    __tablename__ = "recibos_nomina"

    id = Column(Integer, primary_key=True, index=True)
    folio_timbrado = Column(String)
    referencia_spei = Column(String)
    empleado_nombre = Column(String)
    periodo_codigo = Column(String)
    monto_neto = Column(Float)
    fecha_emision = Column(DateTime, default=datetime.utcnow)