"""Acrescenta o centroide de cada município (latitude e longitude).

O I de Moran nos resíduos dos modelos precisa de uma matriz de vizinhança entre os
municípios da amostra; os pesos kNN usam a distância entre centroides. Os valores vêm da
API de malhas do IBGE (`dados_legado/centroides_municipios_ibge.parquet`, carregado por
`etl.carga_centroides`). Anuláveis: códigos sem malha vigente ficam sem coordenada, e as
duas colunas são preenchidas juntas.

Revisão: 0007
Anterior: 0006
Criada em: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DUPLA = sa.Double()


def upgrade() -> None:
    op.add_column("dim_municipios", sa.Column("latitude", DUPLA, nullable=True))
    op.add_column("dim_municipios", sa.Column("longitude", DUPLA, nullable=True))
    op.create_check_constraint(
        op.f("ck_dim_municipios_coordenadas_completas"),
        "dim_municipios",
        "(latitude IS NULL) = (longitude IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_dim_municipios_coordenadas_validas"),
        "dim_municipios",
        "latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_dim_municipios_coordenadas_validas"), "dim_municipios", type_="check"
    )
    op.drop_constraint(
        op.f("ck_dim_municipios_coordenadas_completas"), "dim_municipios", type_="check"
    )
    op.drop_column("dim_municipios", "longitude")
    op.drop_column("dim_municipios", "latitude")
