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

    @field_validator("features_x")
    @classmethod
    def _sem_duplicatas(cls, v: list[FatorPCA]) -> list[FatorPCA]:
        return list(dict.fromkeys(v))  # remove repetidas mantendo a ordem
