"""
Dependências injetáveis da camada de API.

Ficam aqui, e não em core/, porque dependem de services/ (core não importa services).
Nos testes, `app.dependency_overrides[get_indicadores_repo]` troca o repositório por
um falso, sem banco.
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.database import get_db
from novos_fatores_violencia.services.consulta_indicadores import IndicadoresBase
from novos_fatores_violencia.services.pca_service import PCAService


def get_indicadores_repo(session: Annotated[AsyncSession, Depends(get_db)]) -> IndicadoresBase:
    """Entrega o repositório de indicadores ligado à sessão da requisição."""
    return IndicadoresBase(session)


IndicadoresRepoDep = Annotated[IndicadoresBase, Depends(get_indicadores_repo)]


def get_pca_repo(session: Annotated[AsyncSession, Depends(get_db)]) -> PCAService:
    """Entrega o serviço da PCA (leitura dos ajustes) ligado à sessão da requisição."""
    return PCAService(session)


PCARepoDep = Annotated[PCAService, Depends(get_pca_repo)]
