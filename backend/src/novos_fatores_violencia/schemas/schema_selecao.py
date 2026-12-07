"""Contratos da seleção de variáveis para a regressão (roadmap 4.10)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from novos_fatores_violencia.machine_learning.temas_pca import variaveis_pca
from novos_fatores_violencia.schemas.schema_ml import ResultadoOLS

CodIndicador = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,50}$")]


class SelecaoPayloadRequest(BaseModel):
    """
    Procura, entre as candidatas, o subconjunto de `n_variaveis` com VIF ≤ `vif_maximo`
    em todas e melhor `criterio`. Padrão: as 18 variáveis da PCA, busca exaustiva e RMSE
    fora da amostra (partições comuns 5×3).
    """

    model_config = ConfigDict(extra="forbid")

    ano_referencia: int = Field(2010, ge=2000, le=2030)
    pop_minima: int = Field(100_000, ge=20_000, le=1_000_000)
    candidatas: list[CodIndicador] = Field(
        default_factory=variaveis_pca, min_length=2, max_length=60
    )
    n_variaveis: int = Field(5, ge=1, le=10)
    vif_maximo: float = Field(10.0, ge=1.0, le=100.0)
    metodo: Literal["exaustivo", "forward", "backward", "substituicao"] = "exaustivo"
    criterio: Literal["rmse_cv", "aic", "bic", "r2_ajustado"] = "rmse_cv"
    transformation: Literal["boxcox", "log10", "ln", "nenhuma"] = "nenhuma"
    top: int = Field(10, ge=1, le=50)
    avaliacao_aninhada: bool = False

    @field_validator("candidatas")
    @classmethod
    def _sem_repetidas(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class CombinacaoAvaliada(BaseModel):
    posicao: int
    variaveis: list[str]
    vif: dict[str, float]
    vif_max: float
    atende_vif: bool
    r_quadrado: float
    r_quadrado_ajustado: float
    aic: float
    bic: float
    rmse_cv: float
    rmse_cv_dp: float
    r_quadrado_cv: float


class PassoSelecao(BaseModel):
    acao: Literal["entra", "sai", "sai_vif", "troca"]
    variavel: str | None = None
    sai: str | None = None
    entra: str | None = None
    criterio: float | None = None
    vif: float | None = None


class FoldAninhado(BaseModel):
    variaveis: list[str]
    mse: float
    rmse: float
    mae: float
    r_quadrado: float
    corr_quadrado: float


class AvaliacaoAninhada(BaseModel):
    rmse_media: float
    rmse_dp: float
    r_quadrado_media: float
    r_quadrado_dp: float
    por_fold: list[FoldAninhado]


class AmostraSelecao(BaseModel):
    ano: int
    pop_minima: int
    n: int
    n_pop_minima: int
    n_sem_y: int
    n_x_incompleto: int


class ResultadoSelecao(BaseModel):
    metodo: str
    criterio: str
    n_variaveis: int
    vif_maximo: float
    transformacao_y: str
    n_candidatas: int
    n_avaliadas: int
    n_rejeitadas_vif: int
    ranking: list[CombinacaoAvaliada]
    caminho: list[PassoSelecao]
    aninhada: AvaliacaoAninhada | None
    ols_melhor: ResultadoOLS | None
    amostra: AmostraSelecao
    ressalvas: list[str]


class RespostaSelecao(BaseModel):
    status: str
    dados: ResultadoSelecao
