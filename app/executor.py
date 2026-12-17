import time

import db


def analyze(data):
    text = data.decode("utf-8")
    return {"bytes": len(data), "lines": len(text.splitlines()), "words": len(text.split())}


def job():
    with db.cursor() as cur:
        record = db.get_undone_job(cur)
        if not record:
            return False
        try:
            output = analyze(bytes(record["job"]))
            status = "done"
        except UnicodeDecodeError:
            output = {"error": "Input must be UTF-8 text"}
            status = "failed"
        db.job_executed(cur, record["id"], status, output)
    print(f"Job {record['id']} {status}")
    return True


if __name__ == "__main__":
    while True:
        if not job():
            time.sleep(1)
