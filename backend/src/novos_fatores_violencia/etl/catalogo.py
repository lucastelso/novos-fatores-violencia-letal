"""
Catálogo dos indicadores e dos fatores da PCA: a fonte única dos metadados de
`dim_indicadores` e `dim_fatores_pca`.

A carga (`python -m novos_fatores_violencia.etl.carregar --catalogo`) faz upsert pelo
código, então editar um texto aqui e recarregar atualiza o banco. Um indicador novo (de
2022, por exemplo) entra nesta lista antes de qualquer fonte que o use: a carga de uma
fonte recusa códigos fora do catálogo.

Os textos dos indicadores de 2010 vêm do ETL original; `taxa_mvi` e os fatores seguem o
ESTUDO_2010.pdf (seção de dados e Tabelas 5 e 6).
"""

from dataclasses import dataclass
from typing import Final

from novos_fatores_violencia.machine_learning.temas_pca import (
    ANCORAS_SINAL,
    TEMAS_PCA,
    cod_fator,
)


@dataclass(frozen=True, slots=True)
class Indicador:
    cod: str
    nome: str
    explicacao: str
    fonte: str
    # Código da série no Ipeadata, quando o indicador vem de lá
    id_ipea: str | None = None


@dataclass(frozen=True, slots=True)
class Fator:
    tema: str
    nome: str
    explicacao: str

    @property
    def cod(self) -> str:
        return cod_fator(self.tema)

    @property
    def construcao(self) -> str:
        variaveis = ", ".join(TEMAS_PCA[self.tema])
        return (
            f"1º componente principal das variáveis padronizadas: {variaveis}. "
            f"Sinal orientado para que {ANCORAS_SINAL[self.tema]} tenha peso positivo."
        )


INDICADORES: Final[tuple[Indicador, ...]] = (
    # Demografia
    Indicador(
        "pop_total_residente",
        "População Total Residente",
        "Total de habitantes residentes no município.",
        "IBGE",
    ),
    Indicador(
        "pop_rural_residente",
        "População Rural",
        "Habitantes residentes na zona rural.",
        "IBGE",
    ),
    Indicador(
        "pop_urbana_residente",
        "População Urbana",
        "Habitantes residentes na zona urbana.",
        "IBGE",
    ),
    Indicador(
        "pop_homem_residente",
        "População Masculina",
        "Total de habitantes do sexo masculino.",
        "IBGE",
    ),
    Indicador(
        "pop_mulher_residente",
        "População Feminina",
        "Total de habitantes do sexo feminino.",
        "IBGE",
    ),
    Indicador(
        "pop_cor_branca",
        "População Branca",
        "Habitantes autodeclarados de cor branca.",
        "IBGE",
    ),
    Indicador(
        "pop_cor_negra",
        "População Negra",
        "Habitantes autodeclarados de cor preta ou parda.",
        "IBGE",
    ),
    Indicador(
        "esperanca_vida_nascer",
        "Esperança de Vida ao Nascer",
        "Número médio de anos que um recém-nascido espera viver.",
        "IBGE/PNUD",
    ),
    # Desenvolvimento e desigualdade
    Indicador(
        "idhm",
        "Índice de Desenvolvimento Humano Municipal",
        "Medida sintética de longevidade, educação e renda.",
        "PNUD/IPEA",
    ),
    Indicador(
        "gini",
        "Índice de Gini",
        "Medida de desigualdade na distribuição da renda.",
        "IBGE/PNUD",
    ),
    Indicador(
        "theil",
        "Índice de Theil",
        "Medida de desigualdade de renda sensível a transferências na base da distribuição.",
        "IBGE/PNUD",
    ),
    # Educação
    Indicador(
        "analfabetismo_15_anos",
        "Taxa de Analfabetismo (15+ anos)",
        "Percentual de pessoas com 15 anos ou mais que não sabem ler e escrever.",
        "IBGE/PNUD",
    ),
    Indicador(
        "ens_fund_25_anos_ou_mais",
        "Ensino Fundamental Completo (25+ anos)",
        "Percentual da população de 25 anos ou mais com ensino fundamental completo.",
        "IBGE/PNUD",
    ),
    Indicador(
        "ens_medio_25_anos_ou_mais",
        "Ensino Médio Completo (25+ anos)",
        "Percentual da população de 25 anos ou mais com ensino médio completo.",
        "IBGE/PNUD",
    ),
    Indicador(
        "ens_superior_25_anos_ou_mais",
        "Ensino Superior Completo (25+ anos)",
        "Percentual da população de 25 anos ou mais com ensino superior completo.",
        "IBGE/PNUD",
    ),
    # Infraestrutura e saneamento
    Indicador(
        "pop_agua_encanada",
        "Acesso a Água Encanada",
        "Percentual da população em domicílios com água canalizada.",
        "IBGE/PNUD",
    ),
    Indicador(
        "agua_esgotamento_inadequados",
        "Água e Esgoto Inadequados",
        "Percentual da população com acesso inadequado a água e esgotamento sanitário.",
        "IBGE/PNUD",
    ),
    Indicador(
        "coleta_lixo",
        "Coleta de Lixo",
        "Percentual da população em domicílios com coleta de lixo.",
        "IBGE/PNUD",
    ),
    Indicador(
        "rede_esgoto",
        "Rede de Esgoto",
        "Percentual da população em domicílios ligados à rede geral de esgoto ou pluvial.",
        "IBGE/PNUD",
    ),
    Indicador(
        "energia_eletrica",
        "Energia Elétrica",
        "Percentual da população em domicílios com acesso a energia elétrica.",
        "IBGE/PNUD",
    ),
    # Renda e pobreza
    Indicador(
        "renda_percapita",
        "Renda Domiciliar Per Capita",
        "Renda média mensal por habitante.",
        "IBGE/PNUD",
    ),
    Indicador(
        "renda_percapita_5_mais_pobre",
        "Renda do 5º Mais Pobre (1º Quinto)",
        "Renda per capita média dos 20% mais pobres da população.",
        "IBGE/PNUD",
    ),
    Indicador(
        "renda_percapita_2_quinto_mais_pobre",
        "Renda do 2º Quinto Mais Pobre",
        "Renda per capita média do 2º quinto (20% a 40%) mais pobre da população.",
        "IBGE/PNUD",
    ),
    Indicador(
        "renda_percapita_3_quinto_mais_pobre",
        "Renda do 3º Quinto Mais Pobre",
        "Renda per capita média do 3º quinto (40% a 60%) da distribuição.",
        "IBGE/PNUD",
    ),
    Indicador(
        "renda_percapita_4_quinto_mais_pobre",
        "Renda do 4º Quinto Mais Pobre",
        "Renda per capita média do 4º quinto (60% a 80%) da distribuição.",
        "IBGE/PNUD",
    ),
    Indicador(
        "renda_top_10_porcento_maior_renda",
        "Renda dos 10% Mais Ricos",
        "Fração da renda total apropriada pelos 10% mais ricos.",
        "IBGE/PNUD",
    ),
    Indicador(
        "renda_40_porcento_mais_pobre",
        "Renda dos 40% Mais Pobres",
        "Fração da renda total apropriada pelos 40% mais pobres.",
        "IBGE/PNUD",
    ),
    Indicador(
        "prop_extrem_pobres",
        "Proporção de Extrema Pobreza",
        "Percentual de indivíduos com renda domiciliar per capita abaixo da linha de "
        "extrema pobreza.",
        "IBGE/PNUD",
    ),
    Indicador(
        "prop_pobres",
        "Proporção de Pobreza",
        "Percentual de indivíduos com renda domiciliar per capita abaixo da linha de pobreza.",
        "IBGE/PNUD",
    ),
    Indicador(
        "prop_vulneraveis_pobreza",
        "Vulneráveis à Pobreza",
        "Percentual de indivíduos com renda domiciliar per capita inferior a meio "
        "salário mínimo (vulneráveis).",
        "IBGE/PNUD",
    ),
    # Trabalho e emprego
    Indicador(
        "pop_econ_ativa",
        "População Economicamente Ativa (PEA)",
        "Total da população inserida ou buscando inserção no mercado de trabalho.",
        "IBGE/PNUD",
    ),
    Indicador(
        "taxa_pea",
        "Taxa de Atividade (PEA / População)",
        "Percentual da população residente na força de trabalho: pop_econ_ativa / "
        "pop_total_residente × 100, calculado no ETL para cada município e ano. Versão "
        "relativa da PEA, sem o efeito de tamanho do município (roadmap 3.10). O "
        "denominador é a população total, não a em idade ativa, que não está no banco.",
        "Derivado (IBGE/PNUD)",
    ),
    Indicador(
        "formal_trab",
        "Trabalho Formal",
        "Proporção de indivíduos ocupados com vínculo formal de trabalho.",
        "IBGE/PNUD",
    ),
    Indicador(
        "pop_ocup_fund_completo",
        "População Ocupada com Fundamental",
        "Trabalhadores com ensino fundamental completo.",
        "IBGE/PNUD",
    ),
    Indicador(
        "pop_ocup_medio_completo",
        "População Ocupada com Ensino Médio",
        "Trabalhadores com ensino médio completo.",
        "IBGE/PNUD",
    ),
    Indicador(
        "taxa_desocup_18_mais",
        "Taxa de Desocupação (18+ anos)",
        "Percentual da força de trabalho com 18 anos ou mais na condição de desocupada.",
        "IBGE/PNUD",
    ),
    # Segurança e violência letal
    Indicador(
        "homicidios_datasus",
        "Total de Homicídios",
        "Número absoluto de óbitos por agressão.",
        "DATASUS",
    ),
    Indicador(
        "homicidios_feminino",
        "Homicídios de Mulheres",
        "Óbitos femininos por agressão.",
        "DATASUS",
    ),
    Indicador(
        "homicidios_masculino",
        "Homicídios de Homens",
        "Óbitos masculinos por agressão.",
        "DATASUS",
    ),
    Indicador(
        "homicidios_15_29_anos_datasus",
        "Homicídios de Jovens (15 a 29 anos)",
        "Óbitos por agressão na faixa etária de 15 a 29 anos.",
        "DATASUS",
    ),
    Indicador(
        "homicidios_masculino_15_29_anos",
        "Homicídios de Jovens do Sexo Masculino",
        "Óbitos por agressão de homens na faixa etária de 15 a 29 anos.",
        "DATASUS",
    ),
    Indicador(
        "taxa_homicidios_datasus",
        "Taxa de Homicídios (DATASUS)",
        "Homicídios registrados no DATASUS por 100 mil habitantes "
        "(homicidios_datasus / pop_total_residente × 10⁵). Não é a taxa de MVI do estudo.",
        "DATASUS; IBGE",
    ),
    # Variável dependente do estudo
    Indicador(
        "taxa_mvi",
        "Taxa de Mortes Violentas Intencionais (MVI)",
        "Mortes violentas intencionais por 100 mil habitantes: soma de Crimes Violentos "
        "Letais e Intencionais (CVLI) e Mortes por Intervenção de Agente do Estado (MIAE), "
        "calculada pelo IPEA. Variável dependente do estudo; série anual de 2008 a 2022.",
        "IPEA (Atlas da Violência); fonte primária: DATASUS",
    ),
)

FATORES: Final[tuple[Fator, ...]] = (
    Fator(
        "populacao",
        "População",
        "Tamanho total da população do município, com base no número total de residentes "
        "e, em menor grau, na população urbana.",
    ),
    Fator(
        "educacao",
        "Educação",
        "Nível de escolaridade da população. Valor alto indica baixa taxa de analfabetismo "
        "e maior proporção de pessoas com pelo menos o ensino fundamental e o médio "
        "completos.",
    ),
    Fator(
        "infraestrutura",
        "Infraestrutura",
        "Qualidade da infraestrutura básica. Quanto maior o valor, melhor o acesso a coleta "
        "de lixo, energia elétrica, água encanada e saneamento adequado.",
    ),
    Fator(
        "pobreza_desigualdade",
        "Pobreza e Desigualdade",
        "Pobreza e desigualdade de renda. Valor alto indica maior proporção de pobres e "
        "vulneráveis e maior desigualdade (Gini e Theil elevados); a renda dos mais pobres "
        "está inversamente associada ao fator.",
    ),
    Fator(
        "emprego",
        "Emprego",
        "Situação do mercado de trabalho: associado a uma população economicamente ativa "
        "maior e, de forma inversa, à taxa de desocupação de adultos. A PEA é uma contagem, "
        "o que mistura tamanho do município e emprego (ressalva de validade de construto, "
        "ESTADO §4.2).",
    ),
)
