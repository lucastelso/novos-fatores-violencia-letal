#!/usr/bin/env bash
# Reconstrói os dados de 2010 do estudo a partir dos arquivos versionados.
#
#   ./backend/scripts/reproduzir_2010.sh
#
# Funciona num banco vazio (só com o usuário e o database criados) ou num banco já
# carregado: cada passo é idempotente e informa quantas linhas inseriu ou alterou.
# A conexão vem do .env (POSTGRES_*, DB_HOST, DB_PORT); variáveis de ambiente têm
# precedência, então POSTGRES_DB=outro_banco ./backend/scripts/reproduzir_2010.sh
# carrega um banco descartável sem mexer no de desenvolvimento.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "1/6 Schema (Alembic)"
uv run alembic upgrade head

echo "2/6 Catálogo, indicadores de 2010 e série de MVI 2008–2022"
uv run python -m novos_fatores_violencia.etl.carregar \
    --catalogo --fonte censo_2010 --fonte taxas_mvi

echo "3/6 Centroides do IBGE em dim_municipios (pesos espaciais do I de Moran)"
uv run python -m novos_fatores_violencia.etl.carga_centroides

echo "4/6 Escores da PCA do TCC (ajuste legado_2010, padrão de 2010)"
uv run python -m novos_fatores_violencia.etl.carga_fatores_legado

echo "5/6 PCA de 2010 recalculada pelo pipeline (ajuste pca_2010)"
uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2010 --substituir

echo "6/6 Variante com a taxa de atividade no fator Emprego (ajuste pca_2010_taxa_pea)"
uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano 2010 \
    --especificacao taxa_pea --substituir

echo "Pronto. Reinicie o backend para limpar o cache das respostas."
