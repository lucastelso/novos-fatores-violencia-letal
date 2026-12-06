"""Concilia os índices de consolidado_modelagem com o ORM.

O índice (ano_referencia, taxa_violencia) se chamava ix_consolidado_ano_uf no banco, e
existia um segundo índice com a taxa em ordem decrescente que nenhuma consulta usa nem o
ORM declara. Depois desta revisão, `alembic check` não aponta diferenças.

Revisão: 0002
Anterior: 0001
Criada em: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER INDEX ix_consolidado_ano_uf RENAME TO ix_consolidado_ano_taxa")
    op.drop_index("ix_consolidado_ano_taxa_desc", table_name="consolidado_modelagem")


def downgrade() -> None:
    op.create_index(
        "ix_consolidado_ano_taxa_desc",
        "consolidado_modelagem",
        ["ano_referencia", sa.text("taxa_violencia DESC NULLS LAST")],
    )
    op.execute("ALTER INDEX ix_consolidado_ano_taxa RENAME TO ix_consolidado_ano_uf")
