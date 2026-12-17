"""Replay a notification and check two terminal outcomes on the local demo."""
import json
import time
from urllib.request import urlopen
from urllib.parse import urlencode

BASE = "http://127.0.0.1:8082"


def upload(data):
    from urllib.request import Request
    body = (b'--demo\r\nContent-Disposition: form-data; name="file"; filename="demo.txt"\r\n'
            b'Content-Type: application/octet-stream\r\n\r\n' + data + b'\r\n--demo--\r\n')
    req = Request(BASE + "/upload", body, {"Content-Type": "multipart/form-data; boundary=demo"})
    with urlopen(req, timeout=10) as r:
        return json.load(r)["upload_id"]


def post(route, upload_id):
    body = urlencode({"upload_id": upload_id}).encode()
    with urlopen(BASE + route, body, timeout=10) as r:
        return json.load(r)


def await_status(upload_id, status, deliveries):
    for _ in range(90):
        row = post("/results", upload_id)
        if row["deliveries"] == deliveries and row["status"] == status:
            print(json.dumps(row, sort_keys=True))
            return row
        time.sleep(0.5)
    raise RuntimeError(f"Expected {status} after {deliveries} deliveries, got {row}")


def main():
    key = upload(b"one two\nthree\n")
    post("/execute", key)
    post("/execute", key)
    row = await_status(key, "done", 2)
    assert row["output"] == {"lines": 2, "words": 3, "bytes": 14}

    invalid = upload(b"\xff")
    post("/execute", invalid)
    failed = await_status(invalid, "failed", 1)
    post("/execute", invalid)
    replayed = await_status(invalid, "failed", 2)
    assert failed["job_id"] == replayed["job_id"]
    assert failed["output"] == replayed["output"]


if __name__ == "__main__":
    main()
