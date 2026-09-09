# ==============================================================================
# ESTÁGIO 1: BUILDER
# ==============================================================================
FROM python:3.12-slim-bookworm AS builder

# VIRTUAL_ENV e PATH garantem que o uv use esse ambiente nativamente
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml requirements.txt ./

# Cria o ambiente virtual em /opt/venv (FORA da área de risco do COPY)
RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv --python 3.12 /opt/venv && \
    uv pip install -r requirements.txt
    
# Agora o COPY . . joga o código em /app, sem encostar no /opt/venv
COPY . .

# Instala a aplicação no ambiente que já está ativado pelas variáveis de ambiente
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-deps .


# ==============================================================================
# ESTÁGIO 2: RUNTIME
# ==============================================================================
FROM python:3.12-slim-bookworm

# Mantém as variáveis de ativação do ambiente virtual
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src

WORKDIR /app

RUN groupadd -r appgroup && useradd -r -g appgroup -d /app -s /sbin/nologin appuser

# Copia o ambiente virtual intacto do builder
COPY --from=builder --chown=appuser:appgroup /opt/venv /opt/venv

# Copia apenas o código da aplicação
COPY --chown=appuser:appgroup . .

USER appuser

EXPOSE 8000

CMD ["uvicorn", "novos_fatores_violencia.main:app", "--host", "0.0.0.0", "--port", "8000"]