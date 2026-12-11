from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import pika
import json

app = FastAPI(title="Servicio 3 - Orquestador de Nómina")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

URL_CATALOGO = "http://127.0.0.1:8001"
URL_EMPLEADOS = "http://127.0.0.1:8002"
URL_PAGOS = "http://127.0.0.1:8004"

class NominaRequest(BaseModel):
    empleado_id: int
    periodo_id: int
    bono: float = 0.0
    simular_fallo_pago: bool = False

def publicar_evento_rabbitmq(evento: dict, routing_key: str = "nomina.pagada"):
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host="127.0.0.1", port=5672)
    )
    channel = connection.channel()
    channel.exchange_declare(
        exchange="rh_nomina_exchange",
        exchange_type="topic",
        durable=True
    )
    channel.basic_publish(
        exchange="rh_nomina_exchange",
        routing_key=routing_key,
        body=json.dumps(evento),
        properties=pika.BasicProperties(
            delivery_mode=2,
            content_type="application/json"
        )
    )
    connection.close()

@app.get("/health")
def health():
    return {"status": "ok", "service": "orquestador"}

@app.post("/nominas/procesar", status_code=201)
async def procesar_nomina(datos: NominaRequest):
    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. Consultar Empleado
        resp_emp = await client.get(f"{URL_EMPLEADOS}/empleados/{datos.empleado_id}")
        if resp_emp.status_code != 200:
            raise HTTPException(status_code=404, detail="Colaborador no encontrado")
        empleado = resp_emp.json()

        # 2. Consultar Periodo
        resp_per = await client.get(f"{URL_CATALOGO}/periodos/{datos.periodo_id}")
        if resp_per.status_code != 200:
            raise HTTPException(status_code=404, detail="Periodo quincenal no encontrado")
        periodo = resp_per.json()

        # 3. Validar que ESTE empleado específico no haya cobrado ya ESTA quincena
        resp_pagos = await client.get(f"{URL_PAGOS}/pagos")
        if resp_pagos.status_code == 200:
            pagos_existentes = resp_pagos.json()
            if isinstance(pagos_existentes, dict):
                pagos_existentes = next((v for v in pagos_existentes.values() if isinstance(v, list)), [])
            ya_pagado_a_empleado = any(
                int(p.get("empleado_id", 0)) == int(datos.empleado_id)
                and int(p.get("periodo_id", 0)) == int(datos.periodo_id)
                and p.get("estado") == "AUTORIZADO"
                for p in pagos_existentes
            )
            if ya_pagado_a_empleado:
                raise HTTPException(
                    status_code=400,
                    detail=f"{empleado['nombre']} ya tiene pagada la quincena '{periodo['nombre']}'."
                )

        # 4. Calcular monto total
        monto_total = round(
            (empleado["salario_diario"] * empleado["dias_asistidos"])
            + periodo.get("bono_base", 0.0)
            + datos.bono,
            2
        )

        # 5. Bloquear temporalmente el periodo mientras se procesa la transacción (Saga Paso 1)
        resp_bloq = await client.patch(f"{URL_CATALOGO}/periodos/{datos.periodo_id}/bloquear")
        if resp_bloq.status_code != 200:
            raise HTTPException(status_code=400, detail="El periodo está ocupado en otra dispersión en este instante.")

        # 6. Ejecutar dispersión bancaria (Saga Paso 2)
        payload_pago = {
            "empleado_id": empleado["id"],
            "periodo_id": periodo["id"],
            "monto": monto_total,
            "cuenta_clabe": empleado["cuenta_clabe"],
            "simular_fallo": datos.simular_fallo_pago
        }
        resp_pago = await client.post(f"{URL_PAGOS}/pagos/dispersar", json=payload_pago)

        # Si el banco rechaza -> Compensación Saga (liberar periodo)
        if resp_pago.status_code != 201:
            await client.patch(f"{URL_CATALOGO}/periodos/{datos.periodo_id}/liberar")
            detalle_error = "La dispersión bancaria fue rechazada. El periodo permanece disponible."
            try:
                detalle_error = resp_pago.json().get("detail", detalle_error)
            except Exception:
                pass
            raise HTTPException(status_code=400, detail=detalle_error)

        pago_autorizado = resp_pago.json()

        # 7. Liberar periodo en catálogo para que siga disponible para los demás colaboradores
        await client.patch(f"{URL_CATALOGO}/periodos/{datos.periodo_id}/liberar")

        # 8. Publicar evento en RabbitMQ para Recibos y Auditoría
        evento = {
            "evento": "Dispersión de Nómina",
            "empleado_id": empleado["id"],
            "empleado_nombre": empleado["nombre"],
            "rfc": empleado.get("rfc", "XAXX010101000"),
            "email": empleado.get("email", "empleado@empresa.com"),
            "periodo_id": periodo["id"],
            "periodo_codigo": periodo.get("codigo", f"PER-2026-{str(periodo['id']).zfill(2)}"),
            "periodo_nombre": periodo["nombre"],
            "monto": monto_total,
            "monto_total": monto_total,
            "monto_neto": monto_total,
            "referencia_spei": pago_autorizado.get("referencia_spei", "SPEI-00000000"),
            "pago_id": pago_autorizado.get("id", 1)
        }
        try:
            publicar_evento_rabbitmq(evento, routing_key="nomina.pagada")
        except Exception as e:
            print("Advertencia al publicar en RabbitMQ:", e)

        return {
            "mensaje": "Nómina dispersada exitosamente",
            "empleado": empleado["nombre"],
            "periodo": periodo["nombre"],
            "monto": monto_total,
            "pago": pago_autorizado
        }

@app.post("/pruebas/enviar-mensaje-dlq")
def forzar_mensaje_corrupto_dlq():
    payload_invalido = {
        "empleado_id": 999,
        "empleado_nombre": "Payload Corrupto",
        "monto": -5000.0
    }
    publicar_evento_rabbitmq(payload_invalido, routing_key="nomina.pagada")
    return {"mensaje": "Mensaje inválido enviado a RabbitMQ para prueba DLQ"}