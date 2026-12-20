"""Verificação de saúde do Docker: chama /healthz/ no servidor Daphne local.

Envia o primeiro item de ALLOWED_HOSTS como Host; caso contrário, o Django
recusaria a requisição (400), pois 127.0.0.1 geralmente não é permitido.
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
