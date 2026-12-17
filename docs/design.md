# Delivery and recovery

[Back to Cloud Job Queue](../README.md)

RabbitMQ carries a small notification containing an upload ID. PostgreSQL holds the work available to executors. The separation lets the creator finish processing messages while executors are offline.

## The acknowledgement boundary

```mermaid
sequenceDiagram
    participant Q as RabbitMQ
    participant C as Creator
    participant S as S3 store
    participant D as PostgreSQL
    Q->>C: Deliver upload ID
    C->>S: Read object by ID
    S-->>C: File bytes
    C->>D: Upsert job and insert pending result
    D-->>C: Commit
    Note over Q,C: Connection lost before acknowledgement
    Q->>C: Redeliver the same ID
    C->>S: Read the same object
    C->>D: Increment deliveries, keep existing result
    D-->>C: Commit
    C-->>Q: Acknowledge
```

The diagram illustrates a possible failure window. CI exercises duplicate publishes through the API. Unit tests check acknowledgement ordering and simulate a database exception. The tests do not force a network loss at the instant of commit.

### Storage invariants

| Record | Constraint | Why it matters |
| --- | --- | --- |
| `uploads` | UUID primary key | The server chooses an ID independent of the client filename. The object uses that ID as its key. |
| `jobs` | Unique foreign key `upload` | Concurrent deliveries converge on one job. Each committed upsert increments the delivery count. |
| `results` | Primary key `job` | Repeated creation attempts cannot reset a pending or terminal result. |

[Job creation](../app/db.py) uses `INSERT … ON CONFLICT … RETURNING id`. The result insert runs in the same transaction. The first delivery stores up to 64 KiB of input bytes in the job row. That duplicates a small object but lets the executor operate without storage credentials. A larger workload would benefit from storing a reference and streaming the input separately.

### Executing work

The executor selects one pending result with `FOR UPDATE OF r SKIP LOCKED`. A second executor can select another pending row. Analysis and the terminal write occur inside a short transaction. On a worker crash before commit the row lock is released and the result remains pending. A decode error instead commits a failed result with a short explanation.

The text task has no external side effects. A future task that charges an account or sends email would require separate protection against repeating that action. The database constraints guarantee one job row per upload. They cannot ensure a computation runs only once.

## What can still fail?

| Situation | Current behavior |
| --- | --- |
| Object write succeeds and the upload insert fails | An unreferenced object can remain. No cleanup process is included. |
| API loses the response after a broker confirmation | A client can submit the same ID again. The database absorbs the duplicate. |
| Creator fails before commit | The delivery remains unacknowledged. Closing the connection allows RabbitMQ to redeliver it. |
| Invalid message ID | The creator rejects it without requeueing. There is no dead-letter archive. |
| Persistent object-store failure | A valid ID may cycle through failed consumer restarts. A production service needs bounded retry and a dead-letter policy. |
| Executor is offline | Jobs remain pending. The creator can still acknowledge committed work. |
| User submits invalid UTF-8 | The result becomes `failed`. A corrected upload gets a new ID. |

There is a separate interval between upload and publication. The API reports `uploaded` until the creator commits, including while a message is in flight. A `202` response confirms broker acceptance only.

## Reproduce the worker outage

Use an isolated demo stack with no other workload. From the repository root with Bash, run the following.

```bash
python init_env.py
docker compose up --build --wait --wait-timeout 180
docker compose stop executor
PYTHONPATH=. python tests/recovery.py
python demo.py
```

The [recovery script](../tests/recovery.py) waits for both notifications to reach the database, verifies the same pending job and restarts the executor. It then submits a third notification and verifies the completed output is unchanged. The separate demo checks a failure replay. Use `docker compose start executor` if a local check is interrupted while the worker is stopped.

## Local deployment

[Compose](../compose.yaml) starts PostgreSQL, RabbitMQ and an S3-compatible SeaweedFS server. A one-shot initialization container creates the tables and bucket. The web API, creator and executor use the same Python image with separate entry points. Only the API publishes a host port. No cloud accounts are required.

The demo provides no authentication, encryption at rest, rate limiting, data expiry or high availability. Use a disposable local environment and synthetic files. The readiness route checks database access only. Successful end-to-end processing also depends on the broker, object store and workers.
