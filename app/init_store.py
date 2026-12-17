import time

from botocore.exceptions import EndpointConnectionError, ClientError

import db
import sss

db.create_tables()
for attempt in range(10):
    try:
        sss.ensure_bucket()
        break
    except (EndpointConnectionError, ClientError):
        if attempt == 9:
            raise
        time.sleep(2)
