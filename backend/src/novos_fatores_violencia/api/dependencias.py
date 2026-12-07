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
from novos_fatores_violencia.services.otimizacao_rf_service import OtimizacaoRFService
from novos_fatores_violencia.services.pca_service import PCAService
from novos_fatores_violencia.services.random_forest_service import RandomForestService
from novos_fatores_violencia.services.selecao_service import SelecaoVariaveisService


def get_indicadores_repo(session: Annotated[AsyncSession, Depends(get_db)]) -> IndicadoresBase:
    """Entrega o repositório de indicadores ligado à sessão da requisição."""
    return IndicadoresBase(session)


IndicadoresRepoDep = Annotated[IndicadoresBase, Depends(get_indicadores_repo)]


def get_pca_repo(session: Annotated[AsyncSession, Depends(get_db)]) -> PCAService:
    """Entrega o serviço da PCA (leitura dos ajustes) ligado à sessão da requisição."""
    return PCAService(session)


PCARepoDep = Annotated[PCAService, Depends(get_pca_repo)]


def get_rf_repo(session: Annotated[AsyncSession, Depends(get_db)]) -> RandomForestService:
    """Entrega o serviço do Random Forest ligado à sessão da requisição."""
    return RandomForestService(session)


RFRepoDep = Annotated[RandomForestService, Depends(get_rf_repo)]


def get_otimizacao_rf_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> OtimizacaoRFService:
    """Entrega a leitura das otimizações do Random Forest ligada à sessão da requisição."""
    return OtimizacaoRFService(session)


OtimizacaoRFRepoDep = Annotated[OtimizacaoRFService, Depends(get_otimizacao_rf_repo)]


def get_selecao_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> SelecaoVariaveisService:
    """Entrega o serviço da seleção de variáveis ligado à sessão da requisição."""
    return SelecaoVariaveisService(session)


SelecaoRepoDep = Annotated[SelecaoVariaveisService, Depends(get_selecao_repo)]
