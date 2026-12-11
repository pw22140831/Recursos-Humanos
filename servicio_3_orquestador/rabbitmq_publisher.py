import json
import pika

RABBITMQ_HOST = "localhost"
EXCHANGE_NAME = "rh_nomina_exchange"

def publicar_evento(routing_key: str, payload: dict) -> bool:
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host=RABBITMQ_HOST)
    )
    channel = connection.channel()
    channel.exchange_declare(
        exchange=EXCHANGE_NAME,
        exchange_type="topic",
        durable=True
    )
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key=routing_key,
        body=json.dumps(payload),
        properties=pika.BasicProperties(
            delivery_mode=2,  # Mensaje persistente
            content_type="application/json"
        )
    )
    connection.close()
    return True