"""
Especificação da PCA temática do estudo (Tabelas 5 e 6 do ESTUDO_2010.pdf).

As 18 variáveis são agrupadas em 5 temas, e cada tema vira um fator: o primeiro
componente principal das suas variáveis padronizadas. A ordem das variáveis repete a do
legado (`componentes_principais.py`).

O sinal de cada fator é fixado por uma variável âncora com coeficiente positivo
(`ANCORAS_SINAL`). As âncoras reproduzem a orientação da Tabela 6, inclusive a inversão
de Infraestrutura e Emprego (nota 9 do estudo: valores altos indicam melhor
infraestrutura e melhor situação no mercado de trabalho). O TCC multiplicava esses dois
temas por −1, mas o sinal de partida do scikit-learn não é estável entre versões
(`pca_extractor.py`); a âncora dá o mesmo resultado em qualquer versão.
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

ANCORAS_SINAL: Final[dict[str, str]] = {
    "populacao": "pop_total_residente",
    "educacao": "ens_fund_25_anos_ou_mais",
    "infraestrutura": "pop_agua_encanada",
    "pobreza_desigualdade": "prop_pobres",
    "emprego": "pop_econ_ativa",
}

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
