"""
Cliente HTTP mínimo para consumir APIs públicas de terceiros em JSON.

Usa apenas a biblioteca padrão. Qualquer falha (rede, status HTTP ou JSON
inválido) gera ``ExternalServiceError``, permitindo que quem chamou esconda
o recurso com elegância em vez de quebrar a página.
"""

import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEFAULT_TIMEOUT = 5  # segundos
USER_AGENT = "copa-amvi/1.0 (+https://github.com/R4f53l/sd-copa-amvi)"


class ExternalServiceError(Exception):
    """A API de terceiros não pôde ser acessada ou respondeu de forma inválida."""


def get_json(url, params=None, timeout=DEFAULT_TIMEOUT):
    if params:
        url = f"{url}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310
            return json.load(response)
    except (URLError, TimeoutError, ValueError, OSError) as exc:
        raise ExternalServiceError(f"{url}: {exc}") from exc
