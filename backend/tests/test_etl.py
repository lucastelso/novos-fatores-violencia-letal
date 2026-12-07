"""ETL genérico: fontes, catálogo e COPY, sem banco."""

import io
from typing import Any

import polars as pl
import pytest

from novos_fatores_violencia.etl import copia
from novos_fatores_violencia.etl.carga_fatores_legado import TIPOS_ESCORES, ler_escores_legado
from novos_fatores_violencia.etl.carregar import (
    ErroDeCarga,
    _argumentos,
    exigir_catalogo,
    fatos_validos,
    resumo_fatos,
    tabela_catalogo,
)
from novos_fatores_violencia.etl.catalogo import FATORES, INDICADORES
from novos_fatores_violencia.etl.fontes import ESQUEMA_FATOS, acrescentar_derivados, ler_fonte
from novos_fatores_violencia.machine_learning.temas_pca import TEMAS_PCA, variaveis_pca


def test_censo_2010_reproduz_a_carga_do_banco_de_dev() -> None:
    dados = ler_fonte("censo_2010")
    da_fonte = dados.fatos.filter(pl.col("cod_indicador") != "taxa_pea")

    assert dados.municipios.height == 5596
    assert da_fonte.get_column("cod_indicador").n_unique() == 41
    # Contagem de fato_indicadores_brutos no dump de 08/11 (ESTADO §3.2), antes dos derivados
    assert fatos_validos(da_fonte).height == 227_851
    exigir_catalogo(dados.fatos)


def test_taxa_pea_e_a_pea_sobre_a_populacao() -> None:
    larga = (
        ler_fonte("censo_2010")
        .fatos.filter(
            pl.col("cod_indicador").is_in(["pop_econ_ativa", "pop_total_residente", "taxa_pea"])
        )
        .pivot(on="cod_indicador", index="cod_ibge", values="valor_indicador")
        .drop_nulls()
    )
    # Os 5.565 municípios de 2010 (os 31 códigos sem população ficam de fora, ESTADO §3.4)
    assert larga.height == 5565
    feito_a_mao = larga["pop_econ_ativa"] / larga["pop_total_residente"] * 100
    assert (larga["taxa_pea"] - feito_a_mao).abs().max() == 0
    assert 0 < larga["taxa_pea"].min() < larga["taxa_pea"].max() < 100


def test_derivado_com_denominador_nulo_ou_zero_fica_nulo() -> None:
    fatos = pl.DataFrame(
        {
            "cod_ibge": [1, 1, 2, 2, 3],
            "cod_indicador": ["pop_econ_ativa", "pop_total_residente"] * 2 + ["pop_econ_ativa"],
            "ano_referencia": [2010] * 5,
            "valor_indicador": [50.0, 200.0, 10.0, 0.0, 7.0],
        },
        schema=ESQUEMA_FATOS,
    )

    derivados = acrescentar_derivados(fatos).filter(pl.col("cod_indicador") == "taxa_pea")

    # Município 3 não tem população: nenhuma linha; município 2 tem população zero: nulo
    assert derivados.sort("cod_ibge").get_column("valor_indicador").to_list() == [25.0, None]


def test_fonte_sem_os_operandos_nao_ganha_derivados() -> None:
    assert set(ler_fonte("taxas_mvi").fatos.get_column("cod_indicador")) == {"taxa_mvi"}


def test_taxas_mvi_vira_serie_longa_e_2010_e_o_y_do_estudo(fatores_2010: pl.DataFrame) -> None:
    dados = ler_fonte("taxas_mvi")

    anos = dados.fatos.get_column("ano_referencia").unique().sort().to_list()
    assert anos == list(range(2008, 2023))
    assert dados.fatos.height == 5596 * 15
    assert set(dados.fatos.get_column("cod_indicador")) == {"taxa_mvi"}

    taxa_2010 = dados.fatos.filter(pl.col("ano_referencia") == 2010).select(
        pl.col("cod_ibge").cast(pl.Int64).alias("cod"), "valor_indicador"
    )
    juntos = fatores_2010.select("cod", "taxa_violencia").join(taxa_2010, on="cod")
    assert juntos.height == 282
    assert (juntos["taxa_violencia"] - juntos["valor_indicador"]).abs().max() == 0


def test_escores_legados_sao_os_282_do_tcc(fatores_2010: pl.DataFrame) -> None:
    escores = ler_escores_legado()

    assert escores.columns == list(TIPOS_ESCORES)
    assert escores.height == 282
    assert escores.null_count().sum_horizontal().item() == 0
    esperado = fatores_2010.select(pl.col("cod").cast(pl.Int32).alias("cod_ibge"), "fator_emprego")
    assert escores.select("cod_ibge", "fator_emprego").equals(esperado)


def test_catalogo_cobre_a_pca_sem_codigos_repetidos() -> None:
    codigos = [indicador.cod for indicador in INDICADORES]

    assert len(codigos) == len(set(codigos))
    assert set(variaveis_pca()) <= set(codigos)
    assert {fator.tema for fator in FATORES} == set(TEMAS_PCA)
    indicadores, fatores = tabela_catalogo()
    assert indicadores.height == len(INDICADORES)
    assert fatores.get_column("cod_fator").to_list()[0] == "fator_populacao"


def test_fonte_com_indicador_fora_do_catalogo_e_recusada() -> None:
    fatos = pl.DataFrame({"cod_indicador": ["gini", "indicador_novo"]})

    with pytest.raises(ErroDeCarga, match="indicador_novo"):
        exigir_catalogo(fatos)


def test_resumo_conta_nulos_e_nao_finitos_como_descartados() -> None:
    fatos = pl.DataFrame(
        {
            "cod_indicador": ["a", "a", "a", "b"],
            "ano_referencia": [2010, 2011, 2012, 2010],
            "valor_indicador": [1.0, None, float("nan"), 2.0],
        }
    )

    resumo = resumo_fatos(fatos).row(0, named=True)

    assert resumo == {
        "cod_indicador": "a",
        "ano_inicial": 2010,
        "ano_final": 2012,
        "validos": 1,
        "descartados": 2,
    }
    assert fatos_validos(fatos).height == 2


def test_csv_do_copy_preserva_floats_e_nulos() -> None:
    # Valores Float32 promovidos a f64, como os do parquet de 2010
    valores = pl.Series([0.1, 1 / 3, 123456.789, None, 5e-12], dtype=pl.Float32).cast(pl.Float64)
    df = pl.DataFrame({"cod_ibge": [1, 2, 3, 4, 5], "valor_indicador": valores})

    csv = df.write_csv(None, include_header=False)
    lido = pl.read_csv(io.StringIO(csv), has_header=False, new_columns=df.columns)

    assert lido.get_column("valor_indicador").to_list() == valores.to_list()


class _CopiaFalsa:
    def __init__(self) -> None:
        self.escrito: list[str] = []

    async def write(self, dados: str) -> None:
        self.escrito.append(dados)

    async def __aenter__(self) -> "_CopiaFalsa":
        return self

    async def __aexit__(self, *_: object) -> None:
        return None


class _CursorFalso:
    def __init__(self) -> None:
        self.comandos: list[str] = []
        self.copia = _CopiaFalsa()

    async def execute(self, comando: Any) -> None:
        self.comandos.append(comando.as_string())

    def copy(self, comando: Any) -> _CopiaFalsa:
        self.comandos.append(comando.as_string())
        return self.copia

    async def __aenter__(self) -> "_CursorFalso":
        return self

    async def __aexit__(self, *_: object) -> None:
        return None


class _ConexaoFalsa:
    def __init__(self) -> None:
        self.cursor_falso = _CursorFalso()

    def cursor(self) -> _CursorFalso:
        return self.cursor_falso


@pytest.mark.asyncio
async def test_copiar_para_temporaria_cria_a_tabela_e_copia_em_lotes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conexao = _ConexaoFalsa()

    async def conexao_falsa(_: Any) -> _ConexaoFalsa:
        return conexao

    monkeypatch.setattr(copia, "conexao_psycopg", conexao_falsa)
    df = pl.DataFrame({"valor": [1.5, None, 3.0], "cod": [10, 20, 30]})

    await copia.copiar_para_temporaria(
        None,  # type: ignore[arg-type]
        df,
        "_carga_teste",
        {"cod": "integer", "valor": "double precision"},
        lote=2,
    )

    comandos = conexao.cursor_falso.comandos
    assert comandos[0] == 'DROP TABLE IF EXISTS "_carga_teste"'
    assert comandos[1] == (
        'CREATE TEMP TABLE "_carga_teste" ("cod" integer, "valor" double precision) '
        "ON COMMIT DROP"
    )
    assert comandos[2] == 'COPY "_carga_teste" ("cod", "valor") FROM STDIN (FORMAT csv)'
    # Colunas na ordem dos tipos, dois lotes, nulo como campo vazio
    assert conexao.cursor_falso.copia.escrito == ["10,1.5\n20,\n", "30,3.0\n"]


@pytest.mark.asyncio
async def test_copiar_recusa_colunas_diferentes_dos_tipos() -> None:
    with pytest.raises(ValueError, match="não batem"):
        await copia.copiar_para_temporaria(
            None,  # type: ignore[arg-type]
            pl.DataFrame({"a": [1]}),
            "_carga_teste",
            {"b": "integer"},
        )


def test_cli_exige_catalogo_ou_fonte() -> None:
    with pytest.raises(SystemExit):
        _argumentos([])
    assert _argumentos(["--fonte", "censo_2010", "--fonte", "taxas_mvi"]).fonte == [
        "censo_2010",
        "taxas_mvi",
    ]
