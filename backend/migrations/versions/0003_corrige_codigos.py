"""Corrige códigos de indicadores e libera o id_ipea.

- `analalfabetismo_15_anos` → `analfabetismo_15_anos` e `energia_electrica` →
  `energia_eletrica` (erros de digitação do ETL de 2010).
- O código `taxa_violencia` da tabela fato guardava homicídios do DATASUS / população
  × 10⁵, não a taxa de MVI que é a variável dependente do estudo (ESTADO §3.3). Passa a
  se chamar `taxa_homicidios_datasus`, com nome e descrição coerentes; a MVI entra como
  indicador próprio (`taxa_mvi`) pelo ETL.
- `id_ipea` era obrigatório e recebia marcadores `LEGADO_N` sem relação com o Ipeadata.
  Passa a ser anulável: só indicadores que vêm de fato do Ipeadata terão o código.

Revisão: 0003
Anterior: 0002
Criada em: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RENOMEACOES = (
    ("analalfabetismo_15_anos", "analfabetismo_15_anos"),
    ("energia_electrica", "energia_eletrica"),
)

TAXA_ANTIGA = {
    "cod": "taxa_violencia",
    "nome": "Taxa de Violência Letal Urbana",
    "explicacao": "Taxa de Mortes Violentas Intencionais (MVI) padronizada por 100.000 habitantes.",
    "fonte": "IPEA/FBSP",
}
TAXA_NOVA = {
    "cod": "taxa_homicidios_datasus",
    "nome": "Taxa de Homicídios (DATASUS)",
    "explicacao": (
        "Homicídios registrados no DATASUS por 100 mil habitantes "
        "(homicidios_datasus / pop_total_residente × 10⁵). Não é a taxa de MVI do estudo."
    ),
    "fonte": "DATASUS; IBGE",
}

ATUALIZA_TAXA = sa.text(
    "UPDATE dim_indicadores SET cod_indicador = :novo_cod, nome_indicador = :nome, "
    "explicacao_indicador = :explicacao, fonte_indicador = :fonte "
    "WHERE cod_indicador = :antigo_cod"
)


def _renomear(antigo: str, novo: str) -> None:
    op.execute(
        sa.text("UPDATE dim_indicadores SET cod_indicador = :novo WHERE cod_indicador = :antigo")
        .bindparams(antigo=antigo, novo=novo)
    )


def upgrade() -> None:
    for antigo, novo in RENOMEACOES:
        _renomear(antigo, novo)
    op.execute(
        ATUALIZA_TAXA.bindparams(
            antigo_cod=TAXA_ANTIGA["cod"],
            novo_cod=TAXA_NOVA["cod"],
            nome=TAXA_NOVA["nome"],
            explicacao=TAXA_NOVA["explicacao"],
            fonte=TAXA_NOVA["fonte"],
        )
    )

    op.alter_column("dim_indicadores", "id_ipea", existing_type=sa.String(20), nullable=True)
    op.execute("UPDATE dim_indicadores SET id_ipea = NULL WHERE id_ipea LIKE 'LEGADO\\_%'")


def downgrade() -> None:
    # Os marcadores voltam derivados da chave (únicos, como exige a UNIQUE)
    op.execute(
        "UPDATE dim_indicadores SET id_ipea = 'LEGADO_' || (id_dim_indicador - 1) "
        "WHERE id_ipea IS NULL"
    )
    op.alter_column("dim_indicadores", "id_ipea", existing_type=sa.String(20), nullable=False)

    op.execute(
        ATUALIZA_TAXA.bindparams(
            antigo_cod=TAXA_NOVA["cod"],
            novo_cod=TAXA_ANTIGA["cod"],
            nome=TAXA_ANTIGA["nome"],
            explicacao=TAXA_ANTIGA["explicacao"],
            fonte=TAXA_ANTIGA["fonte"],
        )
    )
    for antigo, novo in RENOMEACOES:
        _renomear(novo, antigo)
