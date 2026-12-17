"""Run against the isolated CI stack, with the executor initially stopped."""
import subprocess

from demo import upload, post, await_status


key = upload(b"one two\nthree\n")
post("/execute", key)
first = await_status(key, "pending", 1)
post("/execute", key)
second = await_status(key, "pending", 2)
assert first["job_id"] == second["job_id"]
subprocess.run(["docker", "compose", "start", "executor"], check=True)
done = await_status(key, "done", 2)
assert done["job_id"] == first["job_id"]
assert done["output"]["words"] == 3
post("/execute", key)
replayed = await_status(key, "done", 3)
assert replayed["output"] == done["output"]
assert replayed["job_id"] == done["job_id"]
