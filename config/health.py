"""Verificação de saúde usada pelo Docker, Nginx e monitores externos."""

import logging

from django.db import connection, transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


# Não use ATOMIC_REQUESTS aqui: se o banco cair, a resposta deve ser 503, não 500.
@transaction.non_atomic_requests
@never_cache
@require_GET
def healthz(request):
    """Retorna 200 se o app alcançar o banco; caso contrário, retorna 503."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("Health check failed: database unreachable")
        return JsonResponse({"status": "error", "database": False}, status=503)
    return JsonResponse({"status": "ok", "database": True})
