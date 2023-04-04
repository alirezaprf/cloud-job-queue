import pika



import os
url = os.environ["BROKER_URL"]


connection = pika.BlockingConnection(pika.URLParameters(url))
channel = connection.channel()

channel.queue_declare(queue='test')


def send(msg):
    channel.basic_publish(exchange='', routing_key='test', body=msg)


def sub(callback):
    channel.basic_consume(queue='test', on_message_callback=callback, auto_ack=True)
    channel.start_consuming()


def exm(ch, method, properties, body):
        print(body.decode())
