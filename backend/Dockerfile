# Base: Debian 13 (trixie), slim. O Python dela tem OpenSSL 3.5, a mesma série do
# OpenSSL_jll do Julia 1.12: o juliacall exige que o do Julia não seja mais novo que o do
# Python, porque os dois carregam libssl.so.3 no mesmo processo (o bookworm tem 3.0).

# ==============================================================================
# ESTÁGIO 1: JULIA (MixedModels.jl instalado e pré-compilado; roadmap 4.1)
# ==============================================================================
FROM python:3.12-slim-trixie AS julia

# Versão e sha256 do tarball oficial (julialang-s3 .../checksums/julia-<versão>.sha256)
ARG JULIA_VERSAO=1.12.6
ARG JULIA_SHA256=bbabf3bef19421a9dbd24a767d807606ab85e444323b5a1c73ffe293fa3d079a

# O ":" final acrescenta os depots do próprio Julia (stdlibs já compiladas). Os pacotes
# são compilados para várias gerações de x86-64 (o alvo da distribuição oficial): a VM
# de produção pode ter outra CPU, e um cache incompatível seria recompilado na subida.
ENV JULIA_DEPOT_PATH=/opt/julia_depot: \
    JULIA_CPU_TARGET="generic;sandybridge,-xsaveopt,clone_all;haswell,-rdrnd,base(1);x86-64-v4,-rdrnd,base(1)"

RUN python -c "import urllib.request as u; u.urlretrieve('https://julialang-s3.julialang.org/bin/linux/x64/${JULIA_VERSAO%.*}/julia-${JULIA_VERSAO}-linux-x86_64.tar.gz', '/tmp/julia.tar.gz')" && \
    echo "${JULIA_SHA256}  /tmp/julia.tar.gz" | sha256sum -c - && \
    mkdir -p /opt/julia && \
    tar -xzf /tmp/julia.tar.gz -C /opt/julia --strip-components=1 && \
    rm /tmp/julia.tar.gz

# Project.toml e Manifest.toml versionados: as mesmas versões do ambiente de dev
COPY julia/Project.toml julia/Manifest.toml /opt/julia_projeto/

# Instala e compila no build; o runtime nunca roda Pkg (nem tem os registros)
RUN /opt/julia/bin/julia --project=/opt/julia_projeto --startup-file=no -e \
        'using Pkg; Pkg.instantiate(); Pkg.precompile(strict=true)' && \
    rm -rf /opt/julia_depot/registries /opt/julia_depot/logs


# ==============================================================================
# ESTÁGIO 2: BUILDER (dependências Python)
# ==============================================================================
FROM python:3.12-slim-trixie AS builder

# VIRTUAL_ENV e PATH garantem que o uv use esse ambiente nativamente
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Versão do uv fixa (reprodutibilidade do build)
COPY --from=ghcr.io/astral-sh/uv:0.11.26 /uv /uvx /bin/

COPY pyproject.toml requirements.txt ./

# Cria o ambiente virtual em /opt/venv (FORA da área de risco do COPY)
RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv --python 3.12 /opt/venv && \
    uv pip install -r requirements.txt

# Só o código (o .dockerignore em lista branca deixa .venv, dados e testes fora)
COPY src/ ./src/

# Instala a aplicação no ambiente que já está ativado pelas variáveis de ambiente
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --no-deps .


# ==============================================================================
# ESTÁGIO 3: RUNTIME
# ==============================================================================
FROM python:3.12-slim-trixie

# Ambiente virtual ativado. Julia: o juliacall usa este executável e este projeto sem
# passar pelo juliapkg (nada é resolvido nem instalado em runtime). O depot de /opt é só
# leitura; o de /tmp, à frente, só recebe algo se um cache for inválido nesta CPU.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHON_JULIACALL_EXE=/opt/julia/bin/julia \
    PYTHON_JULIACALL_PROJECT=/opt/julia_projeto \
    JULIA_DEPOT_PATH=/tmp/julia_depot:/opt/julia_depot:

WORKDIR /app

RUN groupadd -r appgroup && useradd -r -g appgroup -d /app -s /sbin/nologin appuser

# Julia, pacotes compilados e projeto: de root, só leitura para o appuser
COPY --from=julia /opt/julia /opt/julia
COPY --from=julia /opt/julia_depot /opt/julia_depot
COPY --from=julia /opt/julia_projeto /opt/julia_projeto

# Copia o ambiente virtual intacto do builder
COPY --from=builder --chown=appuser:appgroup /opt/venv /opt/venv

# Copia apenas o código da aplicação
COPY --chown=appuser:appgroup src/ ./src/

USER appuser

EXPOSE 8000

# X-Forwarded-For só é aceito de conexões vindas da rede Docker (o Nginx) ou do próprio
# host; com "*" o Uvicorn usaria o primeiro IP da lista, que o cliente controla
CMD ["uvicorn", "novos_fatores_violencia.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1,172.16.0.0/12"]
