from uuid import UUID, uuid4

from flask import Flask, request, jsonify

import db
import rmq
import sss

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 80 * 1024  # allow multipart overhead


def requested_id():
    return str(UUID(request.form.get("upload_id", "")))


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify(error="Expected multipart field 'file'"), 400
    data = request.files["file"].read(65537)
    if len(data) > 65536:
        return jsonify(error="Maximum upload size is 64 KiB"), 413

    # Ignore the supplied filename. The server owns the object key.
    upload_id = str(uuid4())
    sss.upload_file(data, upload_id)
    db.add_upload(upload_id)
    return jsonify(upload_id=upload_id), 201


@app.route("/execute", methods=["POST"])
def execute():
    try:
        upload_id = requested_id()
    except ValueError:
        return jsonify(error="Invalid upload ID"), 400
    if not db.get_upload_enable(upload_id):
        return jsonify(error="Upload not found"), 404
    rmq.send(upload_id)
    return jsonify(upload_id=upload_id, accepted=True), 202


@app.route("/results", methods=["POST"])
def results():
    try:
        upload_id = requested_id()
    except ValueError:
        return jsonify(error="Invalid upload ID"), 400
    result = db.get_result(upload_id)
    if not result:
        return jsonify(error="Upload not found"), 404
    return jsonify(result)


@app.get("/ready")
def ready():
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM uploads LIMIT 1")
    return jsonify(ready=True)


if __name__ == "__main__":
    app.run(port=8080)
