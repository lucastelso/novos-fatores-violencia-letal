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

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

# Especificação do TCC (a única até a Etapa 3b). As variantes ficam em ESPECIFICACOES.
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

# O desfecho e as suas variantes: nunca entram como explicativas (seleção de variáveis)
INDICADORES_DO_DESFECHO: Final[frozenset[str]] = frozenset(
    {
        INDICADOR_Y,
        "taxa_homicidios_datasus",
        "homicidios_datasus",
        "homicidios_feminino",
        "homicidios_masculino",
        "homicidios_15_29_anos_datasus",
        "homicidios_masculino_15_29_anos",
    }
)


@dataclass(frozen=True, slots=True)
class EspecificacaoPCA:
    """
    Quais variáveis formam cada tema e qual variável fixa o sinal do fator. Toda
    especificação tem os mesmos 5 temas (as colunas de `consolidado_modelagem`); muda só
    a composição de algum deles. O nome fica gravado em `pca_ajuste.especificacao`.
    """

    nome: str
    descricao: str
    temas: Mapping[str, tuple[str, ...]]
    ancoras: Mapping[str, str]

    def variaveis(self) -> list[str]:
        """As variáveis da PCA, na ordem dos temas."""
        return [variavel for variaveis in self.temas.values() for variavel in variaveis]

    def temas_como_listas(self) -> dict[str, list[str]]:
        return {tema: list(variaveis) for tema, variaveis in self.temas.items()}


ESPECIFICACAO_TCC: Final = "tcc"

ESPECIFICACOES: Final[dict[str, EspecificacaoPCA]] = {
    especificacao.nome: especificacao
    for especificacao in (
        EspecificacaoPCA(
            ESPECIFICACAO_TCC,
            "As 18 variáveis do TCC (Tabela 6 do ESTUDO_2010.pdf).",
            TEMAS_PCA,
            ANCORAS_SINAL,
        ),
        # Roadmap 3.10: a PEA é uma contagem (r = −0,004 com a desocupação) e levava o
        # tamanho do município para o fator Emprego. Aqui ela entra como taxa de
        # atividade (PEA / população × 100); os outros 4 temas não mudam.
        EspecificacaoPCA(
            "taxa_pea",
            "Fator Emprego com a taxa de atividade (taxa_pea) no lugar da PEA absoluta; "
            "demais temas iguais aos do TCC.",
            {**TEMAS_PCA, "emprego": ("taxa_desocup_18_mais", "taxa_pea")},
            {**ANCORAS_SINAL, "emprego": "taxa_pea"},
        ),
    )
}

for _especificacao in ESPECIFICACOES.values():
    if list(_especificacao.temas) != list(TEMAS_PCA):
        raise RuntimeError(f"Especificação {_especificacao.nome}: temas ≠ {list(TEMAS_PCA)}.")
    if any(_especificacao.ancoras[t] not in v for t, v in _especificacao.temas.items()):
        raise RuntimeError(f"Especificação {_especificacao.nome}: âncora fora do tema.")


def obter_especificacao(nome: str) -> EspecificacaoPCA:
    """A especificação pelo nome; ValueError se não existir."""
    try:
        return ESPECIFICACOES[nome]
    except KeyError:
        raise ValueError(
            f"Especificação {nome!r} desconhecida; use uma de {sorted(ESPECIFICACOES)}."
        ) from None


def cod_fator(tema: str) -> str:
    """Código do fator em dim_fatores_pca e coluna em consolidado_modelagem."""
    return f"fator_{tema}"


def variaveis_pca(especificacao: str = ESPECIFICACAO_TCC) -> list[str]:
    """As variáveis da PCA da especificação (18 no TCC), na ordem dos temas."""
    return obter_especificacao(especificacao).variaveis()
