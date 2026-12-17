from contextlib import closing, contextmanager

import psycopg2
from psycopg2.extras import Json, RealDictCursor


@contextmanager
def cursor():
    # libpq uses the PG* environment variables supplied by Compose.
    with closing(psycopg2.connect(connect_timeout=5)) as conn:
        with conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur


def create_tables():
    with cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS uploads (
                id UUID PRIMARY KEY,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id BIGSERIAL PRIMARY KEY,
                upload UUID UNIQUE NOT NULL REFERENCES uploads(id),
                job BYTEA NOT NULL,
                deliveries INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS results (
                job BIGINT PRIMARY KEY REFERENCES jobs(id),
                status TEXT NOT NULL CHECK (status IN ('pending','done','failed')),
                output JSONB,
                execution_date TIMESTAMPTZ
            );
        """)


def add_upload(upload_id):
    with cursor() as cur:
        cur.execute("INSERT INTO uploads (id) VALUES (%s)", (upload_id,))


def get_upload_enable(upload_id):
    with cursor() as cur:
        cur.execute("SELECT id FROM uploads WHERE id = %s", (upload_id,))
        return cur.fetchone() is not None


def add_job(upload_id, job):
    # A replay records another delivery without replacing input or resetting the result.
    with cursor() as cur:
        cur.execute("""
            INSERT INTO jobs (upload, job) VALUES (%s, %s)
            ON CONFLICT (upload) DO UPDATE SET deliveries = jobs.deliveries + 1
            RETURNING id
        """, (upload_id, job))
        job_id = cur.fetchone()["id"]
        cur.execute("""
            INSERT INTO results (job, status) VALUES (%s, 'pending')
            ON CONFLICT (job) DO NOTHING
        """, (job_id,))
    return job_id


def get_undone_job(cur):
    cur.execute("""
        SELECT j.id, j.job FROM jobs j JOIN results r ON r.job = j.id
        WHERE r.status = 'pending' ORDER BY j.id
        LIMIT 1 FOR UPDATE OF r SKIP LOCKED
    """)
    return cur.fetchone()


def job_executed(cur, job_id, status, output):
    cur.execute("""
        UPDATE results SET status = %s, output = %s, execution_date = now()
        WHERE job = %s AND status = 'pending'
    """, (status, Json(output), job_id))


def get_result(upload_id):
    with cursor() as cur:
        cur.execute("""
            SELECT u.id AS upload_id, j.id AS job_id,
                   COALESCE(j.deliveries, 0) AS deliveries,
                   COALESCE(r.status, 'uploaded') AS status, r.output
            FROM uploads u LEFT JOIN jobs j ON u.id = j.upload
            LEFT JOIN results r ON r.job = j.id WHERE u.id = %s
        """, (upload_id,))
        return cur.fetchone()
