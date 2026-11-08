#!/usr/bin/env bash
# Carrega um dump do banco no PostgreSQL do docker-compose (ex.: em outro computador).
#
# Pré-requisitos:
#   - Docker com o plugin compose (docker compose).
#   - Um arquivo .env na raiz do projeto com POSTGRES_USER, POSTGRES_PASSWORD,
#     POSTGRES_DB, DB_HOST e DB_PORT (o .env não é versionado).
#
# Uso (a partir de qualquer pasta):
#   ./infra/postgres/restaurar_banco.sh                 # usa o dump mais recente de infra/postgres/
#   ./infra/postgres/restaurar_banco.sh caminho.dump    # usa um dump específico
#   ./infra/postgres/restaurar_banco.sh -y [caminho]    # não pede confirmação
#
# O que faz:
#   1. Sobe o serviço postgres_db do docker-compose, se ainda não estiver rodando,
#      e espera ele ficar pronto.
#   2. Restaura o dump com pg_restore, em uma única transação: apaga as tabelas
#      do dump que já existirem (--clean --if-exists) e recria tudo. Se der erro
#      no meio, nada é alterado.
#
# Variáveis opcionais:
#   CONTAINER  nome do container do Postgres (padrão: fatores_violencia_postgres)
set -euo pipefail

CONTAINER="${CONTAINER:-fatores_violencia_postgres}"
DIR_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "${DIR_SCRIPT}/../.." && pwd)"

CONFIRMAR=1
if [ "${1:-}" = "-y" ]; then
    CONFIRMAR=0
    shift
fi

# --- Escolha do arquivo -------------------------------------------------------
if [ $# -ge 1 ]; then
    ARQUIVO="$1"
else
    ARQUIVO="$(ls -1 "${DIR_SCRIPT}"/backup_fatores_violencia_*.dump 2>/dev/null | sort | tail -n 1 || true)"
fi

if [ -z "${ARQUIVO:-}" ] || [ ! -f "$ARQUIVO" ]; then
    echo "Erro: nenhum dump encontrado. Informe o caminho: $0 arquivo.dump" >&2
    exit 1
fi

# --- Pré-requisitos -----------------------------------------------------------
if ! command -v docker > /dev/null 2>&1; then
    echo "Erro: docker não encontrado no PATH." >&2
    exit 1
fi

# --- Sobe o banco, se necessário ----------------------------------------------
if [ "$(docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null)" != "true" ]; then
    if [ ! -f "${RAIZ}/.env" ]; then
        echo "Erro: ${RAIZ}/.env não existe. Crie-o com POSTGRES_USER, POSTGRES_PASSWORD," >&2
        echo "POSTGRES_DB, DB_HOST e DB_PORT antes de subir o banco." >&2
        exit 1
    fi
    echo "Subindo o serviço postgres_db..."
    docker compose -f "${RAIZ}/docker-compose.yml" --project-directory "$RAIZ" up -d postgres_db
fi

echo "Aguardando o Postgres ficar pronto..."
for _ in $(seq 1 60); do
    if docker exec "$CONTAINER" sh -c 'pg_isready -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"' 2>/dev/null; then
        PRONTO=1
        break
    fi
    sleep 1
done
if [ -z "${PRONTO:-}" ]; then
    echo "Erro: o Postgres no container '$CONTAINER' não respondeu em 60 s." >&2
    exit 1
fi

# --- Confirmação ---------------------------------------------------------------
BANCO="$(docker exec "$CONTAINER" sh -c 'echo "$POSTGRES_DB"')"
echo "Dump:      $ARQUIVO"
echo "Destino:   banco '$BANCO' no container '$CONTAINER'"
if [ "$CONFIRMAR" -eq 1 ]; then
    read -r -p "As tabelas do dump que já existirem nesse banco serão apagadas e recriadas. Continuar? [s/N] " RESPOSTA
    case "$RESPOSTA" in
        s|S|sim|SIM) ;;
        *) echo "Cancelado."; exit 0 ;;
    esac
fi

# --- Restauração --------------------------------------------------------------
echo "Restaurando..."
docker exec -i "$CONTAINER" sh -c \
    'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges --single-transaction' \
    < "$ARQUIVO"

echo "Banco restaurado com sucesso."
