"""Registra a especificação dos temas em cada ajuste da PCA.

Até aqui todo ajuste usava as 18 variáveis do TCC (`TEMAS_PCA`, constante no código). O
roadmap 3.10 cria uma variante do fator Emprego (taxa de atividade no lugar da PEA
absoluta), e o ajuste passa a dizer de qual especificação vem
(`machine_learning/temas_pca.ESPECIFICACOES`). Os ajustes existentes (`legado_2010`,
`pca_2010`) são da especificação do TCC: o padrão da coluna os cobre.

Revisão: 0005
Anterior: 0004
Criada em: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "pca_ajuste",
        sa.Column(
            "especificacao", sa.String(30), nullable=False, server_default=sa.text("'tcc'")
        ),
    )


def downgrade() -> None:
    op.drop_column("pca_ajuste", "especificacao")
