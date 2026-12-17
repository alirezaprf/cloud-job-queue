import os
from contextlib import closing

import pika

QUEUE = "uploads"


def connect():
    credentials = pika.PlainCredentials(os.environ["MQ_USER"], os.environ["MQ_PASSWORD"])
    return pika.BlockingConnection(pika.ConnectionParameters(
        host=os.environ["MQ_HOST"], credentials=credentials,
        blocked_connection_timeout=10, socket_timeout=5,
    ))


def send(msg):
    with closing(connect()) as connection:
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE, durable=True)
        channel.confirm_delivery()
        channel.basic_publish(
            exchange="", routing_key=QUEUE, body=msg.encode(), mandatory=True,
            properties=pika.BasicProperties(delivery_mode=2),
        )


def sub(callback):
    with closing(connect()) as connection:
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE, durable=True)
        channel.basic_qos(prefetch_count=1)
        channel.basic_consume(queue=QUEUE, on_message_callback=callback, auto_ack=False)
        channel.start_consuming()
