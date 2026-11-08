#!/usr/bin/env bash
# Gera um dump do banco PostgreSQL do projeto a partir do container em execução.
#
# Uso (a partir de qualquer pasta):
#   ./infra/postgres/gerar_dump.sh
#
# Saída: infra/postgres/backup_fatores_violencia_AAAAMMDD_HHMMSS.dump
#   - Formato custom do pg_dump (-Fc): comprimido e restaurável com pg_restore.
#   - Sem dono nem privilégios (--no-owner --no-privileges), para poder ser
#     restaurado com qualquer usuário definido no .env de outra máquina.
#   - Não contém roles nem senhas.
#
# Variáveis opcionais:
#   CONTAINER  nome do container do Postgres (padrão: fatores_violencia_postgres)
set -euo pipefail

CONTAINER="${CONTAINER:-fatores_violencia_postgres}"
DIR_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARQUIVO="${DIR_SCRIPT}/backup_fatores_violencia_$(date +%Y%m%d_%H%M%S).dump"

if [ "$(docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null)" != "true" ]; then
    echo "Erro: o container '$CONTAINER' não está em execução." >&2
    echo "Suba o banco com: docker compose up -d postgres_db" >&2
    exit 1
fi

echo "Gerando dump do container '$CONTAINER'..."
# As credenciais vêm das variáveis de ambiente do próprio container (carregadas do .env).
docker exec "$CONTAINER" sh -c \
    'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --compress=9 --no-owner --no-privileges' \
    > "${ARQUIVO}.tmp"

# Valida o arquivo lendo o índice (TOC) antes de considerá-lo pronto.
docker exec -i "$CONTAINER" pg_restore --list < "${ARQUIVO}.tmp" > /dev/null
mv "${ARQUIVO}.tmp" "$ARQUIVO"

echo "Dump gerado: $ARQUIVO ($(du -h "$ARQUIVO" | cut -f1))"
