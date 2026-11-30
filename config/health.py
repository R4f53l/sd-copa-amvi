"""Health check used by Docker, Nginx and external uptime monitors."""

import logging

from django.db import connection, transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


# Not wrapped in ATOMIC_REQUESTS: a dead database must yield 503, not 500.
@transaction.non_atomic_requests
@never_cache
@require_GET
def healthz(request):
    """Return 200 when the app can reach the database, 503 otherwise."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("Health check failed: database unreachable")
        return JsonResponse({"status": "error", "database": False}, status=503)
    return JsonResponse({"status": "ok", "database": True})
