# Cloud Job Queue

**What happens if the same upload reaches a worker twice?** This Flask and RabbitMQ pipeline keeps one job per upload. Replaying a delivery increments a counter and preserves the job ID and any completed result.

<p>
  <img src="docs/icons/python.svg" width="19" height="19" alt=""> Python &nbsp;&nbsp;
  <img src="docs/icons/flask.svg" width="19" height="19" alt=""> Flask &nbsp;&nbsp;
  <img src="docs/icons/rabbitmq.svg" width="19" height="19" alt=""> RabbitMQ &nbsp;&nbsp;
  <img src="docs/icons/postgresql.svg" width="19" height="19" alt=""> PostgreSQL &nbsp;&nbsp;
  <img src="docs/icons/docker.svg" width="19" height="19" alt=""> Docker
</p>

[Design notes](docs/design.md) · [Recovery test](tests/recovery.py) · [GitHub Actions](https://github.com/alirezaprf/cloud-job-queue/actions/workflows/checks.yml)

## Stop the executor, then replay a message

The [integration run](https://github.com/alirezaprf/cloud-job-queue/actions/runs/50089046495) stopped the executor, submitted the same upload twice and started the executor again. It then sent a third request for the completed upload.

| Step | Job ID | Deliveries | Status | Result |
| --- | ---: | ---: | --- | --- |
| Submit with executor stopped | 1 | 1 | `pending` | — |
| Submit the same upload again | 1 | 2 | `pending` | — |
| Restart executor | 1 | 2 | `done` | 14 bytes, 2 lines, 3 words |
| Replay after completion | 1 | 3 | `done` | Same output |

The test also submitted invalid UTF-8. That job stayed `failed` after replay. IDs are assigned by PostgreSQL and can vary across runs.

## Architecture

```mermaid
flowchart LR
    A["Flask API"] -->|File bytes| S[("SeaweedFS · S3")]
    A -->|Upload ID| Q["RabbitMQ"]
    Q --> C["Job creator"]
    S -->|Read object| C
    C -->|Commit job| D[("PostgreSQL")]
    A <-->|Uploads and results| D
    D <-->|Claim and finish| E["Executor"]
    classDef store fill:#e8f0fd,stroke:#6382ad,color:#1a3e68
    classDef broker fill:#fff3dd,stroke:#bd8539,color:#6e470e
    class D,S store
    class Q broker
```

The API stores an object and publishes its ID on request. The creator reads that object, commits a job and its result row, then acknowledges the delivery. The executor picks pending work from PostgreSQL. [See the transaction boundaries and failure cases](docs/design.md).

## Run locally

Use Python 3.11 and Docker Compose. From the repository root, run the following commands.

```sh
python init_env.py
docker compose up --build --wait --wait-timeout 180
python demo.py
```

The [setup script](init_env.py) generates random credentials in a Git-ignored `.env` and leaves an existing file alone. Keep this file with the local volumes. The [demo](demo.py) uses the Python standard library to submit a valid text file and an invalid byte sequence. It checks repeated delivery and both terminal states.

The API binds to `127.0.0.1:8082`. Only use fictional input. Anyone with local API access and an upload ID can request the corresponding result. The demo retains uploaded objects and database records until the volumes are removed. Stop the services with `docker compose down`.

## HTTP interface

| Route | Request | Response |
| --- | --- | --- |
| `POST /upload` | Multipart field `file`, up to 64 KiB | `201` and a server-generated upload ID |
| `POST /execute` | Form field `upload_id` | `202` after a confirmed publish |
| `POST /results` | Form field `upload_id` | Job ID, delivery count, status and output |
| `GET /ready` | None | `200` if the API can query the uploads table |

The worker counts UTF-8 bytes, lines and whitespace-separated words. It never interprets uploaded text as code. Invalid UTF-8 produces a failed result. Uploading identical bytes twice creates two IDs. To replay a job, reuse the **same ID** with `/execute`.

## Code and verification

- [Flask API](app/api.py) and [S3 storage](app/sss.py)
- [RabbitMQ producer and consumer](app/rmq.py) and [job creation](app/job_creator.py)
- [PostgreSQL transactions](app/db.py) and [executor](app/executor.py)

Run unit tests in a Python virtual environment. The recovery test runs separately in GitHub Actions against the Compose stack.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Project history

I built the original pipeline for the **Cloud Computing course at Amirkabir University of Technology**. The first two commits reconstruct six Python modules from the **April 4–5, 2023** archive. Their dates reflect original file modification times. Credentials and private provider configuration were removed before import.

The original coursework delegated execution to an external service and emailed results. The December 2026 edition keeps the six-module structure, upload and execution routes, message broker, object storage and database-backed executor. It adds a fixed local task, upload IDs for result lookup, explicit acknowledgements, transactional job creation and replay tests. No external execution or email account is needed.

[MIT license](LICENSE) · [Icon credits](docs/icons/README.md)
