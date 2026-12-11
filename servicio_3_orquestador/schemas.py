from pydantic import BaseModel

class ProcesarNominaRequest(BaseModel):
    empleado_id: int
    periodo_id: int
    simular_fallo_pago: bool = False
    simular_payload_corrupto_dlq: bool = False

class ProcesarNominaResponse(BaseModel):
    mensaje: str
    empleado: str
    periodo: str
    monto_total: float
    referencia_pago: str
    evento_publicado: bool