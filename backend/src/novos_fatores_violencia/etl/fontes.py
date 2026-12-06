"""
Fontes dos dados brutos, declaradas por nome.

Cada fonte lê um arquivo versionado e devolve o mesmo formato (`DadosFonte`): os
municípios e as observações em formato longo (município × indicador × ano). A carga
(`etl/carregar.py`) não conhece nenhum arquivo; um ano novo, como o Censo de 2022, é
uma fonte nova neste módulo, com o seu mapa de colunas, e indicadores novos entram
antes no catálogo (`etl/catalogo.py`).

- `censo_2010` (`base_de_dados_completa.parquet`): 41 indicadores de 2010 (IBGE, Atlas DH,
  IPEA, DATASUS) para os 5.596 códigos IBGE;
- `taxas_mvi` (`taxas_mvi_2008_2022.parquet`): taxa de MVI por 100 mil habitantes (IPEA),
  anual, de 2008 a 2022.

Os arquivos vêm do TCC (`legado/dados_brutos/`); a série MVI é cópia byte a byte de
`taxas_de_violencia_2008_2022.parquet` (sha256 `b46aaa8b…26dd5d`).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import polars as pl

DADOS_LEGADO: Final = Path(__file__).resolve().parent.parent / "dados_legado"

ESQUEMA_MUNICIPIOS: Final = {
    "cod_ibge": pl.Int32,
    "nome_municipio": pl.String,
    "uf": pl.String,
    "regiao": pl.String,
}
ESQUEMA_FATOS: Final = {
    "cod_ibge": pl.Int32,
    "cod_indicador": pl.String,
    "ano_referencia": pl.Int16,
    "valor_indicador": pl.Float64,
}


@dataclass(frozen=True, slots=True)
class DadosFonte:
    """
    `municipios`: um registro por código IBGE (ESQUEMA_MUNICIPIOS).
    `fatos`: formato longo (ESQUEMA_FATOS), com os nulos da fonte, para o relatório.
    """

    municipios: pl.DataFrame
    fatos: pl.DataFrame


@dataclass(frozen=True, slots=True)
class Fonte:
    nome: str
    descricao: str
    arquivo: Path
    ler: Callable[[Path], DadosFonte]
    # Nome, UF e região da fonte prevalecem sobre os do banco? Só fontes do IBGE.
    atualiza_municipios: bool


def _municipios(lf: pl.LazyFrame) -> pl.DataFrame:
    return (
        lf.select(
            pl.col("COD").cast(pl.Int32).alias("cod_ibge"),
            pl.col("MUNICIPIO").alias("nome_municipio"),
            pl.col("UF").alias("uf"),
            pl.col("REGIAO").alias("regiao"),
        )
        .unique("cod_ibge")
        .sort("cod_ibge")
        .collect()
    )


# Coluna do parquet → código do indicador no catálogo
COLUNAS_CENSO_2010: Final[dict[str, str]] = {
    "POP_TOTAL_RESIDENTE": "pop_total_residente",
    "POP_RURAL_RESIDENTE": "pop_rural_residente",
    "POP_URBANA_RESIDENTE": "pop_urbana_residente",
    "POP_HOMEM_RESIDENTE": "pop_homem_residente",
    "POP_MULHER_RESIDENTE": "pop_mulher_residente",
    "POP_COR_BRANCA": "pop_cor_branca",
    "POP_COR_NEGRA": "pop_cor_negra",
    "IDHM_2010": "idhm",
    "GINI_2010": "gini",
    "THEIL_2010": "theil",
    "ESPERANCA_VIDA_NASCER": "esperanca_vida_nascer",
    "ANALFABETISMO_15_ANOS": "analfabetismo_15_anos",
    "ENS_FUND_25_ANOS_OU_MAIS": "ens_fund_25_anos_ou_mais",
    "ENS_MEDIO_25_ANOS_OU_MAIS": "ens_medio_25_anos_ou_mais",
    "ENS_SUPERIOR_25_ANOS_OU_MAIS": "ens_superior_25_anos_ou_mais",
    "POP_AGUA_ENCANADA": "pop_agua_encanada",
    "AGUA-ESGOTAMENTO_INADEQUADOS": "agua_esgotamento_inadequados",
    "COLETA_LIXO": "coleta_lixo",
    "REDE_ESGOTO": "rede_esgoto",
    "ENERGIA_ELETRICA": "energia_eletrica",
    "RENDA_PERCAPITA": "renda_percapita",
    "RENDA_PERCAPITA_5_MAIS_POBRE": "renda_percapita_5_mais_pobre",
    "RENDA_PERCAPITA_2°_QUINTO_MAIS_POBRE": "renda_percapita_2_quinto_mais_pobre",
    "RENDA_PERCAPITA_3°_QUINTO_MAIS_POBRE": "renda_percapita_3_quinto_mais_pobre",
    "RENDA_PERCAPITA_4°_QUINTO_MAIS_POBRE": "renda_percapita_4_quinto_mais_pobre",
    "PROP_EXTREM_POBRES": "prop_extrem_pobres",
    "PROP_POBRES": "prop_pobres",
    "PROP_VULNERAVEIS_POBREZA": "prop_vulneraveis_pobreza",
    "RENDA_TOP_10_PORCENTO_MAIOR_RENDA": "renda_top_10_porcento_maior_renda",
    "RENDA_40_PORCENTO_MAIS_POBRE": "renda_40_porcento_mais_pobre",
    "HOMICIDIOS_DATASUS": "homicidios_datasus",
    "HOMICIDIOS_FEMININO": "homicidios_feminino",
    "HOMICIDIOS_MASCULINO": "homicidios_masculino",
    "HOMICIDIOS_15_29_ANOS_DATASUS": "homicidios_15_29_anos_datasus",
    "HOMICIDIOS_MASCULINO_15_29_ANOS": "homicidios_masculino_15_29_anos",
    "POP_ECON_ATIVA": "pop_econ_ativa",
    "FORMAL_TRAB": "formal_trab",
    "POP_OCUP_FUND_COMPLETO": "pop_ocup_fund_completo",
    "POP_OCUP_MEDIO_COMPLETO": "pop_ocup_medio_completo",
    "TAXA_DESOCUP_18_MAIS": "taxa_desocup_18_mais",
    # Homicídios DATASUS / população × 10⁵; não é a MVI do estudo (ESTADO §3.3)
    "TAXA_VIOLENCIA": "taxa_homicidios_datasus",
}


def _ler_censo_2010(arquivo: Path) -> DadosFonte:
    """Base larga de 2010 (um município por linha, um indicador por coluna)."""
    lf = pl.scan_parquet(arquivo)
    fatos = (
        lf.select(
            pl.col("COD").cast(pl.Int32).alias("cod_ibge"),
            # Float32 no parquet; o cast para f64 é exato e igual ao do ETL anterior
            *(
                pl.col(origem).cast(pl.Float64).alias(cod)
                for origem, cod in COLUNAS_CENSO_2010.items()
            ),
        )
        .unpivot(index="cod_ibge", variable_name="cod_indicador", value_name="valor_indicador")
        .with_columns(pl.lit(2010, dtype=pl.Int16).alias("ano_referencia"))
        .select(*ESQUEMA_FATOS)
        .collect()
    )
    return DadosFonte(municipios=_municipios(lf), fatos=fatos)


COLUNA_TAXA_ANUAL: Final = re.compile(r"TAXA_(\d{4})")


def _ler_taxas_mvi(arquivo: Path) -> DadosFonte:
    """Série larga da MVI (`TAXA_2008` … `TAXA_2022`) → `taxa_mvi` por ano."""
    lf = pl.scan_parquet(arquivo)
    colunas_ano = [c for c in lf.collect_schema().names() if COLUNA_TAXA_ANUAL.fullmatch(c)]
    if not colunas_ano:
        raise ValueError(f"Nenhuma coluna TAXA_<ano> em {arquivo.name}.")
    fatos = (
        lf.select(
            pl.col("COD").cast(pl.Int32).alias("cod_ibge"),
            *(pl.col(c).cast(pl.Float64) for c in colunas_ano),
        )
        .unpivot(index="cod_ibge", variable_name="coluna", value_name="valor_indicador")
        .with_columns(
            pl.col("coluna").str.extract(r"(\d{4})").cast(pl.Int16).alias("ano_referencia"),
            pl.lit("taxa_mvi").alias("cod_indicador"),
        )
        .select(*ESQUEMA_FATOS)
        .collect()
    )
    return DadosFonte(municipios=_municipios(lf), fatos=fatos)


FONTES: Final[dict[str, Fonte]] = {
    fonte.nome: fonte
    for fonte in (
        Fonte(
            nome="censo_2010",
            descricao="Indicadores municipais de 2010 do TCC (IBGE, Atlas DH, IPEA, DATASUS)",
            arquivo=DADOS_LEGADO / "base_de_dados_completa.parquet",
            ler=_ler_censo_2010,
            atualiza_municipios=True,
        ),
        Fonte(
            nome="taxas_mvi",
            descricao="Taxa de MVI por 100 mil habitantes, 2008 a 2022 (IPEA)",
            arquivo=DADOS_LEGADO / "taxas_mvi_2008_2022.parquet",
            ler=_ler_taxas_mvi,
            atualiza_municipios=False,
        ),
    )
}


def ler_fonte(nome: str) -> DadosFonte:
    """Lê a fonte e confere o formato (erro claro se o arquivo mudar de estrutura)."""
    fonte = FONTES[nome]
    dados = fonte.ler(fonte.arquivo)
    for df, esquema in ((dados.municipios, ESQUEMA_MUNICIPIOS), (dados.fatos, ESQUEMA_FATOS)):
        if dict(df.schema) != esquema:
            raise ValueError(f"Fonte {nome}: esquema {dict(df.schema)} ≠ {esquema}.")
    return dados
