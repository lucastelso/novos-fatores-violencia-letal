"""Guarda as otimizações de hiperparâmetros do Random Forest.

A busca com validação cruzada aninhada leva minutos (roadmap 4.9) e roda pela linha de
comando (`etl.otimizar_random_forest`); a API só lê o resultado. Cada linha guarda o
espaço de busca, a semente, os hiperparâmetros escolhidos, o desempenho otimista (CV do
contexto completo) e o estimado (folds externos), e o detalhe em JSON. Uma otimização
padrão por ano.

Revisão: 0006
Anterior: 0005
Criada em: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DUPLA = sa.Double()


def upgrade() -> None:
    op.create_table(
        "rf_otimizacao",
        sa.Column("id_rf_otimizacao", sa.Integer(), primary_key=True),
        sa.Column("cod_otimizacao", sa.String(50), nullable=False),
        sa.Column("ano_dados", sa.SmallInteger(), nullable=False),
        sa.Column("especificacao", sa.String(30), nullable=False),
        sa.Column("pop_minima", sa.Integer(), nullable=False),
        sa.Column("n_amostra", sa.Integer(), nullable=False),
        sa.Column("n_iter", sa.Integer(), nullable=False),
        sa.Column("semente", sa.Integer(), nullable=False),
        sa.Column("espaco_busca", JSONB(), nullable=False),
        sa.Column("melhores_hiperparametros", JSONB(), nullable=False),
        sa.Column("r2_cv_completo", DUPLA, nullable=False),
        sa.Column("rmse_cv_completo", DUPLA, nullable=False),
        sa.Column("r2_externo_media", DUPLA, nullable=False),
        sa.Column("r2_externo_dp", DUPLA, nullable=False),
        sa.Column("rmse_externo_media", DUPLA, nullable=False),
        sa.Column("resultado", JSONB(), nullable=False),
        sa.Column("versao_sklearn", sa.String(20), nullable=False),
        sa.Column("duracao_s", DUPLA, nullable=False),
        sa.Column("eh_padrao", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id_rf_otimizacao", name=op.f("pk_rf_otimizacao")),
        sa.UniqueConstraint("cod_otimizacao", name=op.f("uq_rf_otimizacao_cod_otimizacao")),
        sa.CheckConstraint(
            "ano_dados BETWEEN 1990 AND 2100", name=op.f("ck_rf_otimizacao_ano_valido")
        ),
        sa.CheckConstraint("n_iter > 0", name=op.f("ck_rf_otimizacao_n_iter_positivo")),
        sa.CheckConstraint("n_amostra > 0", name=op.f("ck_rf_otimizacao_amostra_positiva")),
    )
    op.create_index(
        "uq_rf_otimizacao_padrao_por_ano",
        "rf_otimizacao",
        ["ano_dados"],
        unique=True,
        postgresql_where=sa.text("eh_padrao"),
    )


def downgrade() -> None:
    op.drop_index("uq_rf_otimizacao_padrao_por_ano", table_name="rf_otimizacao")
    op.drop_table("rf_otimizacao")
