"""Contratos do Random Forest (roadmap 4.5) e das otimizações gravadas (roadmap 4.9)."""

from datetime import datetime
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from novos_fatores_violencia.schemas.schema_ml import (
    AutocorrelacaoEspacial,
    MetricasEscalaTaxa,
    MetricasFolds,
    PontoObservadoPrevisto,
)

CodNome = Field(None, pattern=r"^[a-z0-9_]{1,50}$")


class HiperparametrosRF(BaseModel):
    """Hiperparâmetros informados (origem 'manual'), com os limites da busca do TCC."""

    model_config = ConfigDict(extra="forbid")

    n_estimators: int = Field(313, ge=10, le=500)
    max_depth: int | None = Field(36, ge=1, le=100)
    max_features: int = Field(1, ge=1, le=5, description="Fatores sorteados por divisão")
    min_samples_split: int = Field(3, ge=2, le=50)
    min_samples_leaf: int = Field(2, ge=1, le=50)
    ccp_alpha: float = Field(0.31051051051051054, ge=0.0, le=10.0)
    bootstrap: bool = True


class RFPayloadRequest(BaseModel):
    """
    Random Forest sobre os fatores de um ajuste da PCA. Hiperparâmetros: os do modelo do
    TCC (padrão), os de uma otimização gravada (`cod_otimizacao` ou a padrão do ano) ou
    informados em `manual`.
    """

    model_config = ConfigDict(extra="forbid")

    ano_referencia: int = Field(2010, ge=2000, le=2030)
    ajuste_pca: str | None = CodNome
    hiperparametros: Literal["tcc", "otimizado", "manual"] = "tcc"
    cod_otimizacao: str | None = CodNome
    manual: HiperparametrosRF | None = None
    k_vizinhos: int = Field(
        5, ge=2, le=20, description="Vizinhos de cada município nos pesos do I de Moran"
    )

    @model_validator(mode="after")
    def _coerente(self) -> Self:
        if (self.hiperparametros == "manual") != (self.manual is not None):
            raise ValueError("'manual' vai junto, e só junto, de hiperparametros='manual'.")
        if self.cod_otimizacao is not None and self.hiperparametros != "otimizado":
            raise ValueError("cod_otimizacao só vale com hiperparametros='otimizado'.")
        return self


class PontoParticaoTCC(PontoObservadoPrevisto):
    conjunto: Literal["treino", "teste"]


class ParticaoTCC(BaseModel):
    n_treino: int
    n_teste: int
    r_quadrado_treino: float
    teste: MetricasEscalaTaxa
    observado_previsto: list[PontoParticaoTCC]


class ForaAmostraRF(BaseModel):
    folds: MetricasFolds
    oof: MetricasEscalaTaxa
    observado_previsto: list[PontoObservadoPrevisto]
    # I de Moran dos resíduos fora da amostra; None sem os centroides
    autocorrelacao_espacial: AutocorrelacaoEspacial | None = None


class ImportanciaFator(BaseModel):
    fator: str
    impureza: float = Field(description="Modelo ajustado nos n municípios")
    impureza_particao_tcc: float = Field(description="Modelo da partição 94/6 (Tabela 11)")
    permutacao: float = Field(description="Queda média do R² fora da amostra")
    permutacao_dp: float


class DependenciaParcial(BaseModel):
    fator: str
    grade: list[float]
    media: list[float]


class PontoTemporal(BaseModel):
    ano: int
    n: int
    r_quadrado_particao_tcc: float
    r_quadrado_modelo_completo: float


class MetadadosRF(BaseModel):
    ano: int
    ajuste_pca: str
    especificacao: str
    n: int
    origem_hiperparametros: str
    cod_otimizacao: str | None
    hiperparametros: dict[str, Any]
    versao_sklearn: str


class ResultadoRF(BaseModel):
    metadados: MetadadosRF
    particao_tcc: ParticaoTCC
    dentro_amostra: MetricasEscalaTaxa
    fora_amostra: ForaAmostraRF
    importancias: list[ImportanciaFator]
    dependencia_parcial: list[DependenciaParcial]
    validacao_temporal: list[PontoTemporal]
    ressalvas: list[str]


class RespostaRF(BaseModel):
    status: str
    dados: ResultadoRF


class OtimizacaoRF(BaseModel):
    cod_otimizacao: str
    ano_dados: int
    especificacao: str
    pop_minima: int
    n_amostra: int
    n_iter: int
    semente: int
    melhores_hiperparametros: dict[str, Any]
    r2_cv_completo: float = Field(description="CV do contexto completo (otimista)")
    rmse_cv_completo: float
    r2_externo_media: float = Field(description="Folds externos da CV aninhada")
    r2_externo_dp: float
    rmse_externo_media: float
    versao_sklearn: str
    duracao_s: float
    eh_padrao: bool
    criado_em: datetime


class DetalheOtimizacaoRF(OtimizacaoRF):
    espaco_busca: dict[str, Any]
    resultado: dict[str, Any] = Field(description="cv_completo, externo (por fold) e ranking")


class RespostaDetalheOtimizacaoRF(BaseModel):
    status: str
    dados: DetalheOtimizacaoRF
