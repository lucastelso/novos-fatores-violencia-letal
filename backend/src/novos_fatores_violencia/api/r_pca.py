"""
Leitura dos ajustes da PCA e dos anos com dados. Só GET: os ajustes são gravados pela
linha de comando (`etl/gerar_fatores.py`).
"""

from typing import Annotated, Any

from fastapi import APIRouter, Path

from novos_fatores_violencia.api.cache_respostas import CACHE_DASHBOARD
from novos_fatores_violencia.api.dependencias import PCARepoDep
from novos_fatores_violencia.core.erros_http import NaoEncontrado, com_erros_http
from novos_fatores_violencia.schemas.schema_dashboard import APIResponse
from novos_fatores_violencia.schemas.schema_pca import (
    AjustePCA,
    AnoDisponivel,
    RespostaDetalheAjuste,
)

router = APIRouter(tags=["PCA"])

CodAjuste = Annotated[str, Path(pattern=r"^[a-z0-9_]{1,50}$", description="cod_ajuste")]


@router.get("/pca/ajustes", response_model=APIResponse[AjustePCA])
async def listar_ajustes(repo: PCARepoDep) -> dict[str, Any]:
    """Ajustes da PCA gravados: ano, origem (legado, recalculado, projetado) e amostra."""
    df = await com_erros_http(CACHE_DASHBOARD.obter(("pca_ajustes",), repo.listar_ajustes))
    return {"status": "sucesso", "dados": df.to_dicts()}


@router.get("/pca/ajustes/{cod_ajuste}", response_model=RespostaDetalheAjuste)
async def detalhar_ajuste(cod_ajuste: CodAjuste, repo: PCARepoDep) -> dict[str, Any]:
    """Um ajuste com a variância por fator e as cargas por indicador."""

    async def carregar() -> dict[str, Any]:
        ajustes = await repo.listar_ajustes()
        ajuste = [a for a in ajustes.to_dicts() if a["cod_ajuste"] == cod_ajuste]
        if not ajuste:
            raise NaoEncontrado(f"Ajuste {cod_ajuste} não existe.")
        fatores = await repo.fatores_do_ajuste(cod_ajuste)
        cargas = await repo.cargas_do_ajuste(cod_ajuste)
        return {"ajuste": ajuste[0], "fatores": fatores.to_dicts(), "cargas": cargas.to_dicts()}

    dados = await com_erros_http(CACHE_DASHBOARD.obter(("pca_ajuste", cod_ajuste), carregar))
    return {"status": "sucesso", "dados": dados}


@router.get("/meta/anos", response_model=APIResponse[AnoDisponivel])
async def anos_disponiveis(repo: PCARepoDep) -> dict[str, Any]:
    """Anos com indicadores, se há Y (taxa de MVI) e os ajustes da PCA de cada um."""
    df = await com_erros_http(CACHE_DASHBOARD.obter(("meta_anos",), repo.anos_disponiveis))
    return {"status": "sucesso", "dados": df.to_dicts()}
