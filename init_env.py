"""Generate three local demo credentials. Never overwrite an existing file."""
import os
from pathlib import Path
import secrets

path = Path(__file__).with_name(".env")
try:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    print("Existing .env left untouched.")
else:
    with os.fdopen(fd, "w") as config:
        for name in ("DB_PASSWORD", "MQ_PASSWORD", "STORE_PASSWORD"):
            print(f"{name}={secrets.token_hex(24)}", file=config)
    print("Created local .env. Keep it with the demo volumes and out of Git.")
