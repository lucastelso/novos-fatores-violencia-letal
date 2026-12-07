from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator

FatorPCA = Literal[
    "fator_educacao",
    "fator_infraestrutura",
    "fator_pobreza_desigualdade",
    "fator_emprego",
    "fator_populacao",
]


class OLSPayloadRequest(BaseModel):
    """Parâmetros da regressão linear (OLS) sobre os fatores da PCA."""

    model_config = ConfigDict(extra="forbid")

    ano_referencia: int = Field(2010, ge=2000, le=2030)
    features_x: list[FatorPCA] = Field(
        default_factory=lambda: list(get_args(FatorPCA)), min_length=1
    )
    transformation: Literal["boxcox", "log10", "ln", "nenhuma"] = "boxcox"
    cov_type: Literal["nonrobust", "HC0", "HC1", "HC2", "HC3"] = "HC3"
    test_norm: Literal["shapiro-wilk", "shapiro-francia", "nenhum"] = "shapiro-francia"
    # cod_ajuste da PCA (GET /api/pca/ajustes); omitido, o ajuste padrão do ano
    ajuste_pca: str | None = Field(None, pattern=r"^[a-z0-9_]{1,50}$")

    @field_validator("features_x")
    @classmethod
    def _sem_duplicatas(cls, v: list[FatorPCA]) -> list[FatorPCA]:
        return list(dict.fromkeys(v))  # remove repetidas mantendo a ordem


# Resposta: espelha LinearRegressionEngine.extract_api_metrics


class TesteEstatistico(BaseModel):
    estatistica: float
    p_valor: float


class TesteHeterocedasticidade(TesteEstatistico):
    teste: str


class DiagnosticosOLS(BaseModel):
    # jarque_bera sempre; shapiro_wilk ou shapiro_francia conforme test_norm
    normalidade: dict[str, TesteEstatistico]
    heterocedasticidade: TesteHeterocedasticidade
    vif: dict[str, float]


class MetadadosOLS(BaseModel):
    ajuste_pca: str
    transformacao_y: str
    lambda_boxcox: float | None
    covariancia_tipo: str
    n_observacoes: int
    graus_liberdade_residuos: int


class MetricasEscalaTaxa(BaseModel):
    """Observado × previsto na escala da taxa (previsões revertidas da transformação)."""

    mse: float
    rmse: float
    mae: float
    r_quadrado: float = Field(description="1 − SQR/SQT na escala da taxa")
    corr_quadrado: float


class QualidadeAjusteOLS(BaseModel):
    # Na escala do ajuste (transformada, se houver transformação)
    r_quadrado: float
    r_quadrado_ajustado: float
    f_estatistica: float | None
    f_p_valor: float | None
    log_verossimilhanca: float
    aic: float
    bic: float
    escala_taxa: MetricasEscalaTaxa


class EfeitoMarginal(BaseModel):
    """AME na escala da taxa, com erro-padrão pelo método delta (None se não finito)."""

    ame: float | None
    erro_padrao: float | None
    ic_95: list[float | None]


class ParametrosOLS(BaseModel):
    coeficientes: dict[str, float]
    erros_padrao: dict[str, float]
    p_valores: dict[str, float]
    ic_95: dict[str, list[float]]
    efeito_marginal_medio: dict[str, EfeitoMarginal]
    replicacao_tcc: dict[str, float | None] = Field(
        description="Tabela 10 do TCC: inversa da transformação aplicada a cada coeficiente"
    )


class PontoResiduo(BaseModel):
    unidade: str
    ajustado: float
    residuo: float


class PontoObservadoPrevisto(BaseModel):
    cod_ibge: int | None
    unidade: str
    observado: float
    previsto: float


class PontoQQ(BaseModel):
    quantil_teorico: float
    residuo_observado: float


class VetoresPlotOLS(BaseModel):
    dispersao_residuos: list[PontoResiduo]
    observado_previsto: list[PontoObservadoPrevisto]
    qq_plot: list[PontoQQ]


class ResultadoOLS(BaseModel):
    metadados: MetadadosOLS
    qualidade_ajuste: QualidadeAjusteOLS
    parametros: ParametrosOLS
    diagnosticos: DiagnosticosOLS
    vetores_plot: VetoresPlotOLS
    ressalvas: list[str]


class RespostaOLS(BaseModel):
    status: str
    dados: ResultadoOLS
