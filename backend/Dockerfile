# Imagem de produção: Django servido pelo Daphne (HTTP + WebSocket).
#   docker compose -f docker-compose.prod.yml build   (na raiz do repositório)
# O contexto de build é a pasta backend/.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Os arquivos estáticos são reunidos durante a compilação (sem precisar do banco)
# e copiados para o volume compartilhado servido pelo Nginx ao iniciar.
RUN SECRET_KEY=build-only DEBUG=False \
    DATABASE_URL=sqlite:////tmp/build.sqlite3 \
    python manage.py collectstatic --noinput --verbosity 0 \
    && chmod +x docker/entrypoint.sh \
    && useradd --create-home --uid 1000 app \
    && mkdir -p /app/media /srv/static \
    && chown -R app:app /app/media /srv/static

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "docker/healthcheck.py"]

ENTRYPOINT ["docker/entrypoint.sh"]
CMD ["daphne", "--bind", "0.0.0.0", "--port", "8000", "--proxy-headers", "config.asgi:application"]
