"""Contratos da regressão multinível (RLMM-BC, roadmap 4.4)."""

from typing import Literal, Self, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from novos_fatores_violencia.schemas.schema_ml import (
    EfeitoMarginal,
    FatorPCA,
    MetricasEscalaTaxa,
    MetricasFolds,
    ParticoesCV,
    PesosEspaciais,
    PontoObservadoPrevisto,
    PontoQQ,
    PontoResiduo,
    TesteEstatistico,
    TesteHeterocedasticidade,
    TesteMoran,
)


def _inclinacao_do_tcc() -> list[FatorPCA]:
    """O TCC deixou aleatória só a inclinação do fator Emprego (as demais não convergiram)."""
    return ["fator_emprego"]


class MultinivelPayloadRequest(BaseModel):
    """
    Modelo linear misto sobre os fatores da PCA, com municípios agrupados por UF (ou
    região). O padrão é a especificação do TCC: Box-Cox, os cinco fatores, intercepto e
    inclinação do fator Emprego aleatórios por UF, REML.
    """

    model_config = ConfigDict(extra="forbid")

    ano_referencia: int = Field(2010, ge=2000, le=2030)
    features_x: list[FatorPCA] = Field(
        default_factory=lambda: list(get_args(FatorPCA)), min_length=1
    )
    efeitos_aleatorios: list[FatorPCA] = Field(
        default_factory=_inclinacao_do_tcc,
        description="Fatores com inclinação aleatória por grupo; vazia: só o intercepto",
    )
    grupo: Literal["uf", "regiao", "regiao_uf"] = Field(
        "uf", description="regiao_uf: 3 níveis (intercepto aleatório também por região)"
    )
    transformation: Literal["boxcox", "log10", "ln", "nenhuma"] = "boxcox"
    reml: bool = Field(True, description="REML (padrão do TCC); false: máxima verossimilhança")
    test_norm: Literal["shapiro-wilk", "shapiro-francia", "nenhum"] = "shapiro-francia"
    ajuste_pca: str | None = Field(None, pattern=r"^[a-z0-9_]{1,50}$")
    k_vizinhos: int = Field(
        5, ge=2, le=20, description="Vizinhos de cada município nos pesos do I de Moran"
    )

    @field_validator("features_x", "efeitos_aleatorios")
    @classmethod
    def _sem_duplicatas(cls, v: list[FatorPCA]) -> list[FatorPCA]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _aleatorios_entre_os_fixos(self) -> Self:
        fora = [f for f in self.efeitos_aleatorios if f not in self.features_x]
        if fora:
            raise ValueError(f"Inclinação aleatória sem o efeito fixo correspondente: {fora}.")
        return self


# Resposta: espelha MultinivelEngine.extract_api_metrics (+ metadados do service)


class TamanhoGrupos(BaseModel):
    minimo: int
    mediana: float
    maximo: int


class MetadadosMultinivel(BaseModel):
    ano: int
    ajuste_pca: str
    grupo: Literal["uf", "regiao", "regiao_uf"]
    niveis: int = Field(description="2, ou 3 com as regiões acima das UFs")
    transformacao_y: str
    lambda_boxcox: float | None
    metodo: Literal["REML", "ML"]
    n_observacoes: int
    n_grupos: int
    n_grupos_superior: int | None = Field(description="Regiões, com 3 níveis")
    tamanho_grupos: TamanhoGrupos
    efeitos_aleatorios: list[str] = Field(description="Termos aleatórios, intercepto primeiro")
    convergencia: str = Field(description="Código de retorno do otimizador (NLopt)")
    ajuste_singular: bool = Field(
        description="Σ na fronteira (variância zero ou correlação ±1): termo aleatório demais"
    )
    n_avaliacoes: int
    versoes: dict[str, str] = Field(description="Julia e MixedModels.jl")


class R2Nakagawa(BaseModel):
    """Nakagawa e Schielzeth na forma de Johnson (2014), válida com inclinações aleatórias."""

    marginal: float
    condicional: float
    variancia_fixa: float
    variancia_aleatoria: float
    variancia_residual: float


class ICC(BaseModel):
    """τ₀₀ / (τ₀₀ + σ²); com inclinação aleatória, no ponto em que os fatores valem zero."""

    tau00: float
    sigma2: float
    total: float
    icc: float = Field(description="Mesmo grupo (com 3 níveis, inclui a variância da região)")
    tau00_superior: float | None = Field(description="Variância do intercepto da região")
    icc_superior: float | None = Field(description="Mesma região, UFs diferentes")


class ICCModelos(BaseModel):
    nulo: ICC = Field(description="Só os interceptos (TCC: 0,664 de 1,896)")
    final: ICC = Field(description="Modelo ajustado (TCC: 0,553 de 1,524)")


class MetricasMultinivel(BaseModel):
    condicional: MetricasEscalaTaxa = Field(
        description="ŷ com os BLUPs do grupo (o pseudo-R² do TCC é o corr_quadrado)"
    )
    marginal: MetricasEscalaTaxa = Field(description="ŷ só com os efeitos fixos")


class QualidadeAjusteMultinivel(BaseModel):
    log_verossimilhanca: float = Field(description="Restrita, se REML")
    criterio: Literal["REML", "ML"]
    aic: float | None = Field(description="Só no ML")
    bic: float | None = Field(description="Só no ML")
    r2_nakagawa: R2Nakagawa
    icc: ICCModelos
    escala_taxa: MetricasMultinivel


class ComponentesVariancia(BaseModel):
    termos: list[str]
    covariancia: list[list[float]] = Field(description="Σ dos efeitos aleatórios")
    desvios_padrao: list[float]
    correlacoes: list[list[float | None]]
    variancia_residual: float


class ParametrosMultinivel(BaseModel):
    coeficientes: dict[str, float]
    erros_padrao: dict[str, float]
    p_valores: dict[str, float] = Field(description="Teste z (aproximação normal)")
    ic_95: dict[str, list[float]]
    efeito_marginal_medio: dict[str, EfeitoMarginal] = Field(
        description="AME na escala da taxa, no preditor marginal (UF típica)"
    )
    replicacao_tcc: dict[str, float | None] = Field(
        description="Tabela 10 do TCC: inversa da transformação aplicada a cada coeficiente"
    )
    componentes_variancia: ComponentesVariancia
    componentes_variancia_superior: ComponentesVariancia | None = Field(
        description="Intercepto aleatório da região (3 níveis)"
    )


class AutocorrelacaoMultinivel(BaseModel):
    pesos: PesosEspaciais
    residuos: TesteMoran = Field(description="Resíduos condicionais, por permutação")
    residuos_marginais: TesteMoran = Field(description="y − Xβ (contém o efeito do grupo)")
    y: TesteMoran = Field(description="Taxa observada, por permutação")


class DiagnosticosMultinivel(BaseModel):
    normalidade_nivel1: dict[str, TesteEstatistico]
    normalidade_nivel2: dict[str, dict[str, TesteEstatistico]] = Field(
        description="BLUPs de cada termo aleatório"
    )
    normalidade_nivel3: dict[str, dict[str, TesteEstatistico]] | None = Field(
        description="BLUPs da região (3 níveis)"
    )
    heterocedasticidade: TesteHeterocedasticidade
    vif: dict[str, float]
    autocorrelacao_espacial: AutocorrelacaoMultinivel | None = None


class EfeitoAleatorio(BaseModel):
    blup: float
    erro_padrao_condicional: float
    ic_95: list[float]


class EfeitoGrupo(BaseModel):
    grupo: str
    n_municipios: int
    efeitos: dict[str, EfeitoAleatorio]


class PontoMultinivel(PontoObservadoPrevisto):
    grupo: str
    previsto_marginal: float


class VetoresPlotMultinivel(BaseModel):
    observado_previsto: list[PontoMultinivel]
    dispersao_residuos: list[PontoResiduo]
    qq_plot: list[PontoQQ]


class MetricasForaMultinivel(BaseModel):
    folds: MetricasFolds
    oof: MetricasEscalaTaxa = Field(description="Previsões fora da amostra empilhadas")


class ForaAmostraMultinivel(BaseModel):
    particoes: ParticoesCV
    fracao_teste_sem_grupo_no_treino: float
    condicional: MetricasForaMultinivel
    marginal: MetricasForaMultinivel
    observado_previsto: list[PontoObservadoPrevisto] = Field(
        description="ŷ condicional fora da amostra (média das repetições)"
    )


class ResultadoMultinivel(BaseModel):
    metadados: MetadadosMultinivel
    qualidade_ajuste: QualidadeAjusteMultinivel
    parametros: ParametrosMultinivel
    diagnosticos: DiagnosticosMultinivel
    efeitos_grupo: list[EfeitoGrupo]
    efeitos_grupo_superior: list[EfeitoGrupo] | None
    vetores_plot: VetoresPlotMultinivel
    fora_amostra: ForaAmostraMultinivel | None
    ressalvas: list[str]


class RespostaMultinivel(BaseModel):
    status: str
    dados: ResultadoMultinivel
