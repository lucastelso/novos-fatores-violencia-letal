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
    k_vizinhos: int = Field(
        5, ge=2, le=20, description="Vizinhos de cada município nos pesos do I de Moran"
    )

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


class DistanciaVizinhos(BaseModel):
    mediana: float
    maxima: float


class PesosEspaciais(BaseModel):
    """W: k vizinhos mais próximos entre os municípios da amostra, padronizada na linha."""

    tipo: Literal["knn"]
    k: int
    n: int
    padronizacao: Literal["linha"]
    distancia_vizinho_km: DistanciaVizinhos
    componentes_conexas: int


class TesteMoran(BaseModel):
    estatistica_i: float
    esperado: float = Field(description="E[I] sob a hipótese nula")
    variancia: float | None = Field(description="Var[I] de Cliff e Ord (resíduos de OLS)")
    z: float | None
    p_valor_normal: float | None = Field(description="Bilateral, aproximação normal")
    z_permutacao: float | None
    p_valor_permutacao: float = Field(description="Unilateral, na direção do observado")
    n_permutacoes: int
    semente: int
    inferencia: Literal["analitica", "permutacao"] = Field(
        description="Qual p-valor é a referência para este vetor"
    )


class AutocorrelacaoEspacial(BaseModel):
    pesos: PesosEspaciais
    residuos: TesteMoran
    y: TesteMoran = Field(description="Taxa observada, por permutação")


class DiagnosticosOLS(BaseModel):
    # jarque_bera sempre; shapiro_wilk ou shapiro_francia conforme test_norm
    normalidade: dict[str, TesteEstatistico]
    heterocedasticidade: TesteHeterocedasticidade
    vif: dict[str, float]
    # None sem os centroides (ex.: seleção de variáveis sobre indicadores brutos)
    autocorrelacao_espacial: AutocorrelacaoEspacial | None = None


class MetadadosOLS(BaseModel):
    # Ausente quando o OLS é sobre indicadores brutos (seleção de variáveis)
    ajuste_pca: str | None = None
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


# Comparação de modelos (validação cruzada comum, roadmap 4.8)

# Espelha machine_learning/temas_pca.ESPECIFICACOES (um teste confere)
EspecificacaoPCA = Literal["tcc", "taxa_pea"]
ModeloComparado = Literal["rlm", "log_rlm", "rlm_bc", "rf_tcc", "rlmm_bc", "rlmm_bc_intercepto"]


class ComparacaoPayloadRequest(BaseModel):
    """Modelos e especificações da PCA avaliados nas mesmas partições 5×3."""

    model_config = ConfigDict(extra="forbid")

    ano_referencia: int = Field(2010, ge=2000, le=2030)
    pop_minima: int = Field(100_000, ge=20_000, le=1_000_000)
    especificacoes: list[EspecificacaoPCA] = Field(
        default_factory=lambda: list(get_args(EspecificacaoPCA))[:1], min_length=1
    )
    modelos: list[ModeloComparado] = Field(
        default_factory=lambda: list(get_args(ModeloComparado)), min_length=1
    )

    @field_validator("especificacoes", "modelos")
    @classmethod
    def _sem_repetidos[T: str](cls, v: list[T]) -> list[T]:
        return list(dict.fromkeys(v))


class ResumoFolds(BaseModel):
    media: float
    dp: float


class MetricasFolds(BaseModel):
    rmse: ResumoFolds
    mae: ResumoFolds
    r_quadrado: ResumoFolds


class ResultadoComparado(BaseModel):
    especificacao: str
    modelo: str
    dentro_amostra: MetricasEscalaTaxa
    fora_amostra: MetricasFolds
    oof: MetricasEscalaTaxa = Field(description="Previsões fora da amostra empilhadas")
    observado_previsto: list[PontoObservadoPrevisto]


class ParticoesCV(BaseModel):
    n: int
    n_folds: int
    n_repeticoes: int
    semente: int


class AmostraComparacao(BaseModel):
    ano: int
    pop_minima: int
    n: int
    n_pop_minima: int
    n_sem_y: int
    n_x_incompleto: int


class Comparacao(BaseModel):
    amostra: AmostraComparacao
    particoes: ParticoesCV
    resultados: list[ResultadoComparado]
    ressalvas: list[str]


class RespostaComparacao(BaseModel):
    status: str
    dados: Comparacao
