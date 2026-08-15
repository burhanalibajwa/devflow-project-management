FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/media /app/staticfiles

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/api/schema/ || exit 1

# This Dockerfile is the development image (used by docker-compose.yml,
# which bind-mounts the source tree for hot reload — that's also why it
# stays root rather than dropping to a non-root user; see Dockerfile.prod
# for the hardened production image, which does drop privileges).
#
# Daphne (not gunicorn) is the default here because this service serves
# both the REST API and the /ws/notifications/ WebSocket endpoint over one
# ASGI application — a WSGI server like gunicorn alone can't do the latter.
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
