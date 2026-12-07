"""Contratos da leitura dos ajustes da PCA e dos anos disponíveis."""

from datetime import datetime

from pydantic import BaseModel, Field


class AjustePCA(BaseModel):
    cod_ajuste: str
    ano_dados: int
    origem: str
    ajuste_base: str | None = None
    especificacao: str = Field(description="Composição dos temas: 'tcc' ou uma variante")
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


class VifVariavel(BaseModel):
    variavel: str
    vif: float | None = Field(description="VIF usual, com intercepto (None = infinito)")
    vif_sem_constante: float | None = Field(description="Como na Tabela 4 do TCC")


class VifFator(BaseModel):
    fator: str
    vif: float | None


class DiagnosticoAjuste(BaseModel):
    """Multicolinearidade antes (18 variáveis) e depois (5 fatores) da PCA."""

    n: int
    vif_bruto: list[VifVariavel]
    vif_fatores: list[VifFator]
    variaveis: list[str]
    correlacao_bruta: list[list[float]]
    fatores: list[str]
    correlacao_fatores: list[list[float]]


class RespostaDiagnostico(BaseModel):
    status: str
    dados: DiagnosticoAjuste
