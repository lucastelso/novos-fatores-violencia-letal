"""
Especificação da PCA temática do estudo (Tabelas 5 e 6 do ESTUDO_2010.pdf).

As 18 variáveis são agrupadas em 5 temas, e cada tema vira um fator: o primeiro
componente principal das suas variáveis padronizadas. A ordem das variáveis repete a do
legado (`componentes_principais.py`) para reproduzir os escores, inclusive o sinal.

Os fatores Infraestrutura e Emprego têm o sinal invertido (nota 9 do estudo), para que
valores altos indiquem melhor infraestrutura e melhor situação no mercado de trabalho.
"""

from typing import Final

TEMAS_PCA: Final[dict[str, tuple[str, ...]]] = {
    "populacao": ("pop_total_residente", "pop_urbana_residente"),
    "educacao": (
        "analfabetismo_15_anos",
        "ens_fund_25_anos_ou_mais",
        "ens_medio_25_anos_ou_mais",
    ),
    "infraestrutura": (
        "coleta_lixo",
        "energia_eletrica",
        "agua_esgotamento_inadequados",
        "pop_agua_encanada",
        "rede_esgoto",
    ),
    "pobreza_desigualdade": (
        "prop_pobres",
        "prop_vulneraveis_pobreza",
        "prop_extrem_pobres",
        "theil",
        "gini",
        "renda_percapita_5_mais_pobre",
    ),
    "emprego": ("taxa_desocup_18_mais", "pop_econ_ativa"),
}

TEMAS_INVERTER_SINAL: Final[tuple[str, ...]] = ("infraestrutura", "emprego")

# Recorte da amostra do estudo: municípios com pelo menos 100 mil habitantes
POP_MINIMA_PADRAO: Final[int] = 100_000

# Variável dependente: taxa de MVI do ano dos dados (indicador do catálogo)
INDICADOR_Y: Final[str] = "taxa_mvi"


def cod_fator(tema: str) -> str:
    """Código do fator em dim_fatores_pca e coluna em consolidado_modelagem."""
    return f"fator_{tema}"


def variaveis_pca() -> list[str]:
    """As 18 variáveis da PCA, na ordem dos temas."""
    return [variavel for variaveis in TEMAS_PCA.values() for variavel in variaveis]
