"""Contratos da leitura dos ajustes da PCA e dos anos disponíveis."""

from datetime import datetime

from pydantic import BaseModel


class AjustePCA(BaseModel):
    cod_ajuste: str
    ano_dados: int
    origem: str
    ajuste_base: str | None = None
    pop_minima: int
    n_amostra: int
    eh_padrao: bool
    versao_sklearn: str | None = None
    descricao: str | None = None
    criado_em: datetime


class FatorAjuste(BaseModel):
    cod_fator: str
    nome_fator: str
    autovalor: float
    variancia_explicada: float
    sinal_invertido: bool


class CargaAjuste(BaseModel):
    cod_fator: str
    cod_indicador: str
    nome_indicador: str
    coeficiente: float
    carga_fatorial: float
    media: float
    desvio: float


class DetalheAjuste(BaseModel):
    """Ajuste com variância e cargas (vazias no legado; as da base, no projetado)."""

    ajuste: AjustePCA
    fatores: list[FatorAjuste]
    cargas: list[CargaAjuste]


class RespostaDetalheAjuste(BaseModel):
    status: str
    dados: DetalheAjuste


class AnoDisponivel(BaseModel):
    ano: int
    n_indicadores: int
    tem_y: bool
    ajustes: list[str]
    ajuste_padrao: str | None = None
