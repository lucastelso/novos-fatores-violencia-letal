FROM python:3.12-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_SYSTEM_PYTHON=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN groupadd -r appgroup && useradd -r -g appgroup -d /app -s /sbin/nologin appuser

COPY --chown=appuser:appgroup . .

RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system .

USER appuser

EXPOSE 8000

CMD ["uvicorn", "novos_fatores_violencia.main:app", "--host", "0.0.0.0", "--port", "8000"]