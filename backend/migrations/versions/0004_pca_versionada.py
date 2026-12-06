"""Versiona a PCA: ajustes, variância por fator, cargas e escores por ajuste.

Até aqui consolidado_modelagem guardava um único conjunto de escores por ano, sem dizer de
que PCA eles vinham. Para reproduzir 2010 e receber 2022 (reajustado ou projetado nos
componentes de 2010), cada conjunto de escores passa a pertencer a um ajuste
(`pca_ajuste`), que guarda a amostra, a origem e, quando calculado pelo pipeline, a
variância (`pca_fator_ajuste`) e os coeficientes, médias e desvios (`pca_carga`).

Os escores já existentes são os do TCC: viram o ajuste `legado_2010`, padrão de 2010.
Também entram CHECKs de ano e de taxa não negativa.

Revisão: 0004
Anterior: 0003
Criada em: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ANO_VALIDO = "BETWEEN 1990 AND 2100"


def upgrade() -> None:
    op.create_table(
        "pca_ajuste",
        sa.Column("id_pca_ajuste", sa.Integer(), primary_key=True),
        sa.Column("cod_ajuste", sa.String(50), nullable=False),
        sa.Column("ano_dados", sa.SmallInteger(), nullable=False),
        sa.Column("origem", sa.String(20), nullable=False),
        sa.Column("id_ajuste_base", sa.Integer(), nullable=True),
        sa.Column("pop_minima", sa.Integer(), nullable=False),
        sa.Column("n_amostra", sa.Integer(), nullable=False),
        sa.Column("random_state", sa.Integer(), nullable=True),
        sa.Column("versao_sklearn", sa.String(20), nullable=True),
        sa.Column("eh_padrao", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id_pca_ajuste", name=op.f("pk_pca_ajuste")),
        sa.UniqueConstraint("cod_ajuste", name=op.f("uq_pca_ajuste_cod_ajuste")),
        sa.ForeignKeyConstraint(
            ["id_ajuste_base"],
            ["pca_ajuste.id_pca_ajuste"],
            name=op.f("fk_pca_ajuste_id_ajuste_base_pca_ajuste"),
        ),
        sa.CheckConstraint(
            "origem IN ('legado', 'recalculado', 'projetado')",
            name=op.f("ck_pca_ajuste_origem_valida"),
        ),
        sa.CheckConstraint(
            "(origem = 'projetado') = (id_ajuste_base IS NOT NULL)",
            name=op.f("ck_pca_ajuste_base_so_na_projecao"),
        ),
        sa.CheckConstraint(f"ano_dados {ANO_VALIDO}", name=op.f("ck_pca_ajuste_ano_valido")),
        sa.CheckConstraint("n_amostra > 0", name=op.f("ck_pca_ajuste_amostra_positiva")),
    )
    op.create_index(
        "uq_pca_ajuste_padrao_por_ano",
        "pca_ajuste",
        ["ano_dados"],
        unique=True,
        postgresql_where=sa.text("eh_padrao"),
    )

    op.create_table(
        "pca_fator_ajuste",
        sa.Column("id_pca_ajuste", sa.Integer(), nullable=False),
        sa.Column("id_dim_fator", sa.Integer(), nullable=False),
        sa.Column("autovalor", sa.Double(), nullable=False),
        sa.Column("variancia_explicada", sa.Double(), nullable=False),
        sa.Column("sinal_invertido", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id_pca_ajuste", "id_dim_fator", name=op.f("pk_pca_fator_ajuste")),
        sa.ForeignKeyConstraint(
            ["id_pca_ajuste"],
            ["pca_ajuste.id_pca_ajuste"],
            name=op.f("fk_pca_fator_ajuste_id_pca_ajuste_pca_ajuste"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["id_dim_fator"],
            ["dim_fatores_pca.id_dim_fator"],
            name=op.f("fk_pca_fator_ajuste_id_dim_fator_dim_fatores_pca"),
        ),
        sa.CheckConstraint(
            "variancia_explicada > 0 AND variancia_explicada <= 1",
            name=op.f("ck_pca_fator_ajuste_variancia_valida"),
        ),
    )

    op.create_table(
        "pca_carga",
        sa.Column("id_pca_ajuste", sa.Integer(), nullable=False),
        sa.Column("id_dim_indicador", sa.Integer(), nullable=False),
        sa.Column("id_dim_fator", sa.Integer(), nullable=False),
        sa.Column("coeficiente", sa.Double(), nullable=False),
        sa.Column("media", sa.Double(), nullable=False),
        sa.Column("desvio", sa.Double(), nullable=False),
        sa.PrimaryKeyConstraint("id_pca_ajuste", "id_dim_indicador", name=op.f("pk_pca_carga")),
        sa.ForeignKeyConstraint(
            ["id_dim_indicador"],
            ["dim_indicadores.id_dim_indicador"],
            name=op.f("fk_pca_carga_id_dim_indicador_dim_indicadores"),
        ),
        sa.ForeignKeyConstraint(
            ["id_pca_ajuste", "id_dim_fator"],
            ["pca_fator_ajuste.id_pca_ajuste", "pca_fator_ajuste.id_dim_fator"],
            name=op.f("fk_pca_carga_id_pca_ajuste_pca_fator_ajuste"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("desvio > 0", name=op.f("ck_pca_carga_desvio_positivo")),
    )

    # Escores existentes = TCC. Banco vazio: nenhum ajuste é criado.
    op.add_column("consolidado_modelagem", sa.Column("id_pca_ajuste", sa.Integer(), nullable=True))
    op.execute(
        """
        INSERT INTO pca_ajuste
            (cod_ajuste, ano_dados, origem, pop_minima, n_amostra, eh_padrao, descricao)
        SELECT 'legado_2010', 2010, 'legado', 100000, count(*), true,
               'Escores da PCA temática do TCC (dados_legado/fatores_pca.parquet).'
        FROM consolidado_modelagem
        WHERE ano_referencia = 2010
        HAVING count(*) > 0
        """
    )
    op.execute(
        """
        UPDATE consolidado_modelagem AS c
        SET id_pca_ajuste = a.id_pca_ajuste
        FROM pca_ajuste AS a
        WHERE a.cod_ajuste = 'legado_2010' AND c.ano_referencia = 2010
        """
    )
    # Falha aqui se houver escores de outro ano sem ajuste (não há, até esta revisão)
    op.alter_column("consolidado_modelagem", "id_pca_ajuste", nullable=False)
    op.create_foreign_key(
        op.f("fk_consolidado_modelagem_id_pca_ajuste_pca_ajuste"),
        "consolidado_modelagem",
        "pca_ajuste",
        ["id_pca_ajuste"],
        ["id_pca_ajuste"],
        ondelete="CASCADE",
    )
    op.drop_constraint("uq_consolidado_ano_mun", "consolidado_modelagem", type_="unique")
    op.create_unique_constraint(
        "uq_consolidado_ajuste_ano_mun",
        "consolidado_modelagem",
        ["id_pca_ajuste", "ano_referencia", "id_dim_municipio"],
    )
    op.create_check_constraint(
        op.f("ck_consolidado_modelagem_taxa_nao_negativa"),
        "consolidado_modelagem",
        "taxa_violencia >= 0",
    )
    op.create_check_constraint(
        op.f("ck_consolidado_modelagem_ano_valido"),
        "consolidado_modelagem",
        f"ano_referencia {ANO_VALIDO}",
    )
    op.create_check_constraint(
        op.f("ck_fato_indicadores_brutos_ano_valido"),
        "fato_indicadores_brutos",
        f"ano_referencia {ANO_VALIDO}",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_fato_indicadores_brutos_ano_valido"), "fato_indicadores_brutos", type_="check"
    )
    op.drop_constraint(
        op.f("ck_consolidado_modelagem_ano_valido"), "consolidado_modelagem", type_="check"
    )
    op.drop_constraint(
        op.f("ck_consolidado_modelagem_taxa_nao_negativa"), "consolidado_modelagem", type_="check"
    )
    # Volta a um conjunto de escores por ano: fica só o ajuste padrão de cada ano
    op.execute(
        """
        DELETE FROM consolidado_modelagem AS c
        USING pca_ajuste AS a
        WHERE a.id_pca_ajuste = c.id_pca_ajuste AND NOT a.eh_padrao
        """
    )
    op.drop_constraint("uq_consolidado_ajuste_ano_mun", "consolidado_modelagem", type_="unique")
    op.create_unique_constraint(
        "uq_consolidado_ano_mun", "consolidado_modelagem", ["ano_referencia", "id_dim_municipio"]
    )
    op.drop_constraint(
        op.f("fk_consolidado_modelagem_id_pca_ajuste_pca_ajuste"),
        "consolidado_modelagem",
        type_="foreignkey",
    )
    op.drop_column("consolidado_modelagem", "id_pca_ajuste")
    op.drop_table("pca_carga")
    op.drop_table("pca_fator_ajuste")
    op.drop_index("uq_pca_ajuste_padrao_por_ano", table_name="pca_ajuste")
    op.drop_table("pca_ajuste")
