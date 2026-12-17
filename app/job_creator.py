from uuid import UUID

import rmq
import db
import sss


def recv(ch, method, properties, body):
    try:
        upload_id = str(UUID(body.decode("ascii")))
    except ValueError:
        ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        return

    data = sss.read_file(upload_id)
    job_id = db.add_job(upload_id, data)
    # The transaction must commit before we acknowledge the broker message.
    ch.basic_ack(delivery_tag=method.delivery_tag)
    print(f"Accepted job {job_id}")


if __name__ == "__main__":
    rmq.sub(recv)
