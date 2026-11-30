"""Docker HEALTHCHECK: call /healthz/ on the local Daphne server.

Sends the first ALLOWED_HOSTS entry as Host, otherwise Django would reject
the request (400) because 127.0.0.1 is usually not an allowed host.
"""

import os
import sys
import urllib.request

host = os.environ.get("ALLOWED_HOSTS", "localhost").split(",")[0].strip()
request = urllib.request.Request(
    "http://127.0.0.1:8000/healthz/", headers={"Host": host or "localhost"}
)
try:
    with urllib.request.urlopen(request, timeout=4) as response:
        sys.exit(0 if response.status == 200 else 1)
except Exception as error:
    print(f"unhealthy: {error}", file=sys.stderr)
    sys.exit(1)
