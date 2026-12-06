#!/usr/bin/env bash
# Gera o dump só de schema do banco em execução para .claude/schemas/schema.sql,
# a referência que o Claude (e quem escreve queries) lê antes de tocar no SQL.
#
# Uso (a partir de qualquer pasta), depois de cada migração do Alembic:
#   ./infra/postgres/gerar_schema.sh
#
# Remove do dump o que muda a cada execução sem mudar o schema (comentários,
# SETs de sessão e as linhas \restrict/\unrestrict, que o pg_dump 17 gera com
# um token aleatório), para o diff do git mostrar só mudanças reais.
#
# Variáveis opcionais:
#   CONTAINER  nome do container do Postgres (padrão: fatores_violencia_postgres)
set -euo pipefail

CONTAINER="${CONTAINER:-fatores_violencia_postgres}"
DIR_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "${DIR_SCRIPT}/../.." && pwd)"
SAIDA="${RAIZ}/.claude/schemas/schema.sql"

if [ "$(docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null)" != "true" ]; then
    echo "Erro: o container '$CONTAINER' não está em execução." >&2
    exit 1
fi

{
    echo "-- Schema do banco (pg_dump --schema-only), gerado por infra/postgres/gerar_schema.sh."
    echo "-- Não edite à mão: o schema muda só por migração do Alembic (backend/migrations/)."
    echo
    docker exec "$CONTAINER" sh -c \
        'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --schema-only --no-owner --no-privileges' \
        | grep -v -E '^(--|SET |SELECT pg_catalog\.set_config|\\restrict|\\unrestrict)' \
        | cat -s
} > "${SAIDA}.tmp"

mv "${SAIDA}.tmp" "$SAIDA"
echo "Schema gerado: $SAIDA"
