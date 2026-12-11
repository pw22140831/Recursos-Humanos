import json
import time
import pika
from database import SessionLocal
from models import RegistroAuditoria

RABBITMQ_HOST = "localhost"
EXCHANGE_NAME = "rh_nomina_exchange"
QUEUE_NAME = "cola_auditoria_rh"
DLX_NAME = "rh_auditoria_dlx"
DLQ_NAME = "cola_auditoria_rh_dlq"

def procesar_auditoria(ch, method, properties, body):
    try:
        data = json.loads(body.decode("utf-8"))
        db = SessionLocal()
        log = RegistroAuditoria(
            tipo_evento=data.get("evento", "Dispersión de Nómina"),
            detalle=f"Empleado: {data.get('empleado_nombre')} | Periodo: {data.get('periodo_codigo')} | Monto: ${data.get('monto')}",
            referencia=data.get("referencia_spei", "N/A"),
        )
        db.add(log)
        db.commit()
        db.close()
        ch.basic_ack(delivery_tag=method.delivery_tag)
        print(f"[Worker B - Auditoría] Evento registrado: {data.get('referencia_spei')}")
    except Exception as e:
        print(f"[Worker B - Error] {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

def iniciar_consumidor():
    while True:
        try:
            connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
            channel = connection.channel()

            channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="topic", durable=True)
            channel.exchange_declare(exchange=DLX_NAME, exchange_type="fanout", durable=True)

            channel.queue_declare(queue=DLQ_NAME, durable=True)
            channel.queue_bind(exchange=DLX_NAME, queue=DLQ_NAME)

            channel.queue_declare(
                queue=QUEUE_NAME,
                durable=True,
                arguments={"x-dead-letter-exchange": DLX_NAME},
            )
            channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME, routing_key="nomina.pagada")

            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=QUEUE_NAME, on_message_callback=procesar_auditoria)
            print(f"[*] Worker B escuchando en '{QUEUE_NAME}'...")
            channel.start_consuming()
        except Exception as e:
            print(f"[Worker B] Esperando conexión a RabbitMQ ({e})...")
            time.sleep(3)