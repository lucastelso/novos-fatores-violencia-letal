"""Baseline: o schema como estava no banco de dev em 06/12/2026.

Escrito à mão a partir do pg_dump --schema-only (.claude/schemas/schema.sql), e não do
ORM, para que `alembic stamp 0001` num banco existente seja verdadeiro. Por isso inclui
os dois índices de consolidado_modelagem que o ORM não declara (ix_consolidado_ano_uf e
ix_consolidado_ano_taxa_desc); a 0002 os concilia com o ORM.

Banco existente: `alembic stamp 0001` e depois `alembic upgrade head`.
Banco novo: `alembic upgrade head`.

Revisão: 0001
Anterior: nenhuma
Criada em: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "dim_indicadores",
        sa.Column("id_dim_indicador", sa.Integer(), primary_key=True),
        sa.Column("id_ipea", sa.String(20), nullable=False),
        sa.Column("cod_indicador", sa.String(50), nullable=False),
        sa.Column("nome_indicador", sa.String(255), nullable=False),
        sa.Column("explicacao_indicador", sa.Text(), nullable=True),
        sa.Column("fonte_indicador", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id_dim_indicador", name="pk_dim_indicadores"),
        sa.UniqueConstraint("cod_indicador", name="uq_dim_indicadores_cod_indicador"),
        sa.UniqueConstraint("id_ipea", name="uq_dim_indicadores_id_ipea"),
        sa.UniqueConstraint("id_ipea", "cod_indicador", name="uq_dim_indicadores_ipea_cod"),
    )
    op.create_index("ix_dim_indicadores_cod_indicador", "dim_indicadores", ["cod_indicador"])
    op.create_index("ix_dim_indicadores_id_ipea", "dim_indicadores", ["id_ipea"])

    op.create_table(
        "dim_municipios",
        sa.Column("id_dim_municipio", sa.Integer(), primary_key=True),
        sa.Column("cod_ibge", sa.Integer(), nullable=False),
        sa.Column("nome_municipio", sa.String(255), nullable=False),
        sa.Column("uf", sa.String(2), nullable=False),
        sa.Column("regiao", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("id_dim_municipio", name="pk_dim_municipios"),
        sa.UniqueConstraint("cod_ibge", name="uq_dim_municipios_cod_ibge"),
    )
    op.create_index("ix_dim_municipios_cod_ibge", "dim_municipios", ["cod_ibge"])
    op.create_index(
        "ix_dim_municipios_id_dim_municipio", "dim_municipios", ["id_dim_municipio"]
    )
    op.create_index("ix_dim_municipios_uf", "dim_municipios", ["uf"])

    op.create_table(
        "fato_indicadores_brutos",
        sa.Column("id_fato", sa.Integer(), primary_key=True),
        sa.Column("id_dim_municipio", sa.Integer(), nullable=False),
        sa.Column("id_dim_indicador", sa.Integer(), nullable=False),
        sa.Column("ano_referencia", sa.SmallInteger(), nullable=False),
        sa.Column("valor_indicador", sa.Double(), nullable=False),
        sa.PrimaryKeyConstraint("id_fato", name="pk_fato_indicadores_brutos"),
        sa.ForeignKeyConstraint(
            ["id_dim_municipio"],
            ["dim_municipios.id_dim_municipio"],
            name="fk_fato_indicadores_brutos_id_dim_municipio_dim_municipios",
        ),
        sa.ForeignKeyConstraint(
            ["id_dim_indicador"],
            ["dim_indicadores.id_dim_indicador"],
            name="fk_fato_indicadores_brutos_id_dim_indicador_dim_indicadores",
        ),
        sa.UniqueConstraint(
            "ano_referencia", "id_dim_municipio", "id_dim_indicador", name="uq_fato_ano_mun_ind"
        ),
    )
    op.create_index(
        "ix_fato_indicadores_ano_municipio",
        "fato_indicadores_brutos",
        ["ano_referencia", "id_dim_municipio"],
    )

    op.create_table(
        "dim_fatores_pca",
        sa.Column("id_dim_fator", sa.Integer(), primary_key=True),
        sa.Column("cod_fator", sa.String(50), nullable=False),
        sa.Column("nome_fator", sa.String(255), nullable=False),
        sa.Column("construcao_fator", sa.Text(), nullable=True),
        sa.Column("explicacao_fator", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id_dim_fator", name="pk_dim_fatores_pca"),
        sa.UniqueConstraint("cod_fator", name="uq_dim_fatores_pca_cod_fator"),
    )

    op.create_table(
        "consolidado_modelagem",
        sa.Column("id_consolidado", sa.Integer(), primary_key=True),
        sa.Column("id_dim_municipio", sa.Integer(), nullable=False),
        sa.Column("ano_referencia", sa.SmallInteger(), nullable=False),
        sa.Column("taxa_violencia", sa.Double(), nullable=True),
        sa.Column("fator_populacao", sa.Double(), nullable=True),
        sa.Column("fator_educacao", sa.Double(), nullable=True),
        sa.Column("fator_infraestrutura", sa.Double(), nullable=True),
        sa.Column("fator_pobreza_desigualdade", sa.Double(), nullable=True),
        sa.Column("fator_emprego", sa.Double(), nullable=True),
        sa.PrimaryKeyConstraint("id_consolidado", name="pk_consolidado_modelagem"),
        sa.ForeignKeyConstraint(
            ["id_dim_municipio"],
            ["dim_municipios.id_dim_municipio"],
            name="fk_consolidado_modelagem_id_dim_municipio_dim_municipios",
        ),
        sa.UniqueConstraint("ano_referencia", "id_dim_municipio", name="uq_consolidado_ano_mun"),
    )
    op.create_index(
        "ix_consolidado_ano_uf", "consolidado_modelagem", ["ano_referencia", "taxa_violencia"]
    )
    op.create_index(
        "ix_consolidado_ano_taxa_desc",
        "consolidado_modelagem",
        ["ano_referencia", sa.text("taxa_violencia DESC NULLS LAST")],
    )


def downgrade() -> None:
    op.drop_table("consolidado_modelagem")
    op.drop_table("dim_fatores_pca")
    op.drop_table("fato_indicadores_brutos")
    op.drop_table("dim_municipios")
    op.drop_table("dim_indicadores")
