import json
import time
import uuid
import pika
from database import SessionLocal
from models import ReciboNomina

RABBITMQ_HOST = "localhost"
EXCHANGE_NAME = "rh_nomina_exchange"
QUEUE_NAME = "cola_recibos_nomina"
DLX_NAME = "rh_nomina_dlx"
DLQ_NAME = "cola_recibos_nomina_dlq"
MAX_REINTENTOS = 3

def procesar_mensaje(ch, method, properties, body):
    headers = properties.headers or {}
    intentos = headers.get("x-retry-count", 0)

    try:
        data = json.loads(body.decode("utf-8"))
        print(f"[Worker A - Recibos] Recibido (intento {intentos + 1}): {data}")

        # Validación estricta: si monto <= 0 o faltan datos, dispara error controlado
        if "monto" not in data or float(data["monto"]) <= 0:
            raise ValueError(f"Payload corrupto: monto inválido ({data.get('monto')})")

        db = SessionLocal()
        recibo = ReciboNomina(
            folio_timbrado=f"CFDI-{uuid.uuid4().hex[:10].upper()}",
            referencia_spei=data["referencia_spei"],
            empleado_nombre=data["empleado_nombre"],
            periodo_codigo=data["periodo_codigo"],
            monto_neto=float(data["monto"]),
        )
        db.add(recibo)
        db.commit()
        db.close()

        ch.basic_ack(delivery_tag=method.delivery_tag)
        print(f"[Worker A - Recibos] Recibo guardado y ACK enviado.")

    except Exception as e:
        print(f"[Worker A - Error] {e}")
        if intentos + 1 < MAX_REINTENTOS:
            time.sleep(1)
            nuevos_headers = dict(headers)
            nuevos_headers["x-retry-count"] = intentos + 1
            ch.basic_publish(
                exchange=EXCHANGE_NAME,
                routing_key=method.routing_key,
                body=body,
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    headers=nuevos_headers
                ),
            )
            ch.basic_ack(delivery_tag=method.delivery_tag)
            print(f"[Worker A - Reintento] Reencolado intento {intentos + 1}/{MAX_REINTENTOS}")
        else:
            # Agotados los reintentos: NACK sin requeue -> RabbitMQ lo envía a cola_recibos_nomina_dlq
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            print(f"[Worker A - DLQ] Reintentos agotados. Mensaje enviado a {DLQ_NAME}")

def iniciar_consumidor():
    while True:
        try:
            connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
            channel = connection.channel()

            # Declarar Exchange principal y Dead Letter Exchange (DLX)
            channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="topic", durable=True)
            channel.exchange_declare(exchange=DLX_NAME, exchange_type="fanout", durable=True)

            # Declarar Dead Letter Queue (DLQ)
            channel.queue_declare(queue=DLQ_NAME, durable=True)
            channel.queue_bind(exchange=DLX_NAME, queue=DLQ_NAME)

            # Declarar cola principal enlazada al DLX
            args = {"x-dead-letter-exchange": DLX_NAME}
            channel.queue_declare(queue=QUEUE_NAME, durable=True, arguments=args)
            channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME, routing_key="nomina.pagada")

            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=QUEUE_NAME, on_message_callback=procesar_mensaje)
            print(f"[*] Worker A escuchando en '{QUEUE_NAME}' (DLQ: '{DLQ_NAME}')...")
            channel.start_consuming()
        except Exception as e:
            print(f"[Worker A] Esperando conexión a RabbitMQ ({e})...")
            time.sleep(3)