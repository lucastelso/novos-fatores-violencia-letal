"""
CLI da carga do catálogo e dos dados brutos.

    uv run python -m novos_fatores_violencia.etl.carregar --catalogo
    uv run python -m novos_fatores_violencia.etl.carregar --fonte censo_2010 --fonte taxas_mvi

Pressupõe `uv run alembic upgrade head`. A carga é idempotente: o upsert usa as
constraints únicas e só regrava o que mudou, então rodar de novo informa zero linhas
alteradas. Cada etapa (catálogo, cada fonte) roda numa transação própria: entra inteira
ou não muda nada. Valores nulos ou não finitos da fonte não são gravados (a tabela fato
não aceita nulo); o relatório conta quantos foram descartados por indicador.

Depois de carregar, reinicie o backend: o cache das respostas vive no processo.
"""

import argparse
import asyncio
from collections.abc import Sequence

import polars as pl
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from novos_fatores_violencia.core.database import AsyncSessionLocal, engine
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.etl.catalogo import FATORES, INDICADORES
from novos_fatores_violencia.etl.copia import copiar_para_temporaria
from novos_fatores_violencia.etl.fontes import FONTES, DadosFonte, ler_fonte

# A API usa 18 s; a carga de ~230 mil linhas precisa de folga
TEMPO_LIMITE_ETL = "10min"

SQL_INDICADORES = """
    INSERT INTO dim_indicadores
        (cod_indicador, nome_indicador, explicacao_indicador, fonte_indicador, id_ipea)
    SELECT cod_indicador, nome_indicador, explicacao_indicador, fonte_indicador, id_ipea
    FROM _carga_indicadores
    ON CONFLICT (cod_indicador) DO UPDATE SET
        nome_indicador = EXCLUDED.nome_indicador,
        explicacao_indicador = EXCLUDED.explicacao_indicador,
        fonte_indicador = EXCLUDED.fonte_indicador,
        id_ipea = EXCLUDED.id_ipea
    WHERE (dim_indicadores.nome_indicador, dim_indicadores.explicacao_indicador,
           dim_indicadores.fonte_indicador, dim_indicadores.id_ipea)
        IS DISTINCT FROM
          (EXCLUDED.nome_indicador, EXCLUDED.explicacao_indicador,
           EXCLUDED.fonte_indicador, EXCLUDED.id_ipea)
"""

SQL_FATORES = """
    INSERT INTO dim_fatores_pca (cod_fator, nome_fator, construcao_fator, explicacao_fator)
    SELECT cod_fator, nome_fator, construcao_fator, explicacao_fator FROM _carga_fatores
    ON CONFLICT (cod_fator) DO UPDATE SET
        nome_fator = EXCLUDED.nome_fator,
        construcao_fator = EXCLUDED.construcao_fator,
        explicacao_fator = EXCLUDED.explicacao_fator
    WHERE (dim_fatores_pca.nome_fator, dim_fatores_pca.construcao_fator,
           dim_fatores_pca.explicacao_fator)
        IS DISTINCT FROM
          (EXCLUDED.nome_fator, EXCLUDED.construcao_fator, EXCLUDED.explicacao_fator)
"""

SQL_MUNICIPIOS_ATUALIZA = """
    INSERT INTO dim_municipios (cod_ibge, nome_municipio, uf, regiao)
    SELECT cod_ibge, nome_municipio, uf, regiao FROM _carga_municipios
    ON CONFLICT (cod_ibge) DO UPDATE SET
        nome_municipio = EXCLUDED.nome_municipio,
        uf = EXCLUDED.uf,
        regiao = EXCLUDED.regiao
    WHERE (dim_municipios.nome_municipio, dim_municipios.uf, dim_municipios.regiao)
        IS DISTINCT FROM (EXCLUDED.nome_municipio, EXCLUDED.uf, EXCLUDED.regiao)
"""

# Fontes que não são do IBGE só acrescentam códigos novos
SQL_MUNICIPIOS_SO_NOVOS = """
    INSERT INTO dim_municipios (cod_ibge, nome_municipio, uf, regiao)
    SELECT cod_ibge, nome_municipio, uf, regiao FROM _carga_municipios
    ON CONFLICT (cod_ibge) DO NOTHING
"""

SQL_INDICADORES_FORA_DO_BANCO = """
    SELECT DISTINCT t.cod_indicador
    FROM _carga_fatos AS t
    LEFT JOIN dim_indicadores AS i ON i.cod_indicador = t.cod_indicador
    WHERE i.id_dim_indicador IS NULL
    ORDER BY 1
"""

SQL_FATOS = """
    INSERT INTO fato_indicadores_brutos
        (id_dim_municipio, id_dim_indicador, ano_referencia, valor_indicador)
    SELECT m.id_dim_municipio, i.id_dim_indicador, t.ano_referencia, t.valor_indicador
    FROM _carga_fatos AS t
    JOIN dim_municipios AS m ON m.cod_ibge = t.cod_ibge
    JOIN dim_indicadores AS i ON i.cod_indicador = t.cod_indicador
    ON CONFLICT (ano_referencia, id_dim_municipio, id_dim_indicador) DO UPDATE SET
        valor_indicador = EXCLUDED.valor_indicador
    WHERE fato_indicadores_brutos.valor_indicador IS DISTINCT FROM EXCLUDED.valor_indicador
"""

TIPOS_INDICADORES = {
    "cod_indicador": "varchar(50)",
    "nome_indicador": "varchar(255)",
    "explicacao_indicador": "text",
    "fonte_indicador": "text",
    "id_ipea": "varchar(20)",
}
TIPOS_FATORES = {
    "cod_fator": "varchar(50)",
    "nome_fator": "varchar(255)",
    "construcao_fator": "text",
    "explicacao_fator": "text",
}
TIPOS_MUNICIPIOS = {
    "cod_ibge": "integer",
    "nome_municipio": "varchar(255)",
    "uf": "varchar(2)",
    "regiao": "varchar(20)",
}
TIPOS_FATOS = {
    "cod_ibge": "integer",
    "cod_indicador": "varchar(50)",
    "ano_referencia": "smallint",
    "valor_indicador": "double precision",
}


class ErroDeCarga(Exception):
    """Dado incompatível com o banco; a transação é desfeita."""


async def _executar(sessao: AsyncSession, comando: str) -> int:
    resultado = await sessao.execute(text(comando))
    return int(getattr(resultado, "rowcount", 0) or 0)


async def iniciar_carga(sessao: AsyncSession) -> None:
    """Abre a transação da carga com um tempo limite de consulta maior que o da API."""
    await sessao.execute(text(f"SET LOCAL statement_timeout = '{TEMPO_LIMITE_ETL}'"))


def tabela_catalogo() -> tuple[pl.DataFrame, pl.DataFrame]:
    """Indicadores e fatores do catálogo como DataFrames prontos para o COPY."""
    indicadores = pl.DataFrame(
        {
            "cod_indicador": [i.cod for i in INDICADORES],
            "nome_indicador": [i.nome for i in INDICADORES],
            "explicacao_indicador": [i.explicacao for i in INDICADORES],
            "fonte_indicador": [i.fonte for i in INDICADORES],
            "id_ipea": [i.id_ipea for i in INDICADORES],
        },
        schema={coluna: pl.String for coluna in TIPOS_INDICADORES},
    )
    fatores = pl.DataFrame(
        {
            "cod_fator": [f.cod for f in FATORES],
            "nome_fator": [f.nome for f in FATORES],
            "construcao_fator": [f.construcao for f in FATORES],
            "explicacao_fator": [f.explicacao for f in FATORES],
        }
    )
    return indicadores, fatores


async def carregar_catalogo() -> None:
    indicadores, fatores = tabela_catalogo()
    async with AsyncSessionLocal() as sessao:
        await iniciar_carga(sessao)
        await copiar_para_temporaria(sessao, indicadores, "_carga_indicadores", TIPOS_INDICADORES)
        n_indicadores = await _executar(sessao, SQL_INDICADORES)
        await copiar_para_temporaria(sessao, fatores, "_carga_fatores", TIPOS_FATORES)
        n_fatores = await _executar(sessao, SQL_FATORES)
        await sessao.commit()
    logger.info(
        "Catálogo: %d indicadores (%d inseridos ou alterados); %d fatores (%d).",
        indicadores.height,
        n_indicadores,
        fatores.height,
        n_fatores,
    )


def resumo_fatos(fatos: pl.DataFrame) -> pl.DataFrame:
    """Contagens por indicador (sem conteúdo de registros): anos, válidos e descartados."""
    valido = pl.col("valor_indicador").is_not_null() & pl.col("valor_indicador").is_finite()
    return (
        fatos.group_by("cod_indicador")
        .agg(
            pl.col("ano_referencia").min().alias("ano_inicial"),
            pl.col("ano_referencia").max().alias("ano_final"),
            valido.sum().alias("validos"),
            (~valido).sum().alias("descartados"),
        )
        .sort("cod_indicador")
    )


def fatos_validos(fatos: pl.DataFrame) -> pl.DataFrame:
    return fatos.filter(
        pl.col("valor_indicador").is_not_null() & pl.col("valor_indicador").is_finite()
    )


def exigir_catalogo(fatos: pl.DataFrame) -> None:
    """Todo código da fonte precisa estar no catálogo (`etl/catalogo.py`)."""
    catalogados = {i.cod for i in INDICADORES}
    fora = sorted(set(fatos.get_column("cod_indicador").unique()) - catalogados)
    if fora:
        raise ErroDeCarga(f"Indicadores fora do catálogo: {fora}. Inclua-os em etl/catalogo.py.")


async def carregar_fonte(nome: str) -> None:
    fonte = FONTES[nome]
    logger.info("Fonte %s: lendo %s.", nome, fonte.arquivo.name)
    dados: DadosFonte = await asyncio.to_thread(ler_fonte, nome)
    exigir_catalogo(dados.fatos)
    resumo = await asyncio.to_thread(resumo_fatos, dados.fatos)
    validos = await asyncio.to_thread(fatos_validos, dados.fatos)

    async with AsyncSessionLocal() as sessao:
        await iniciar_carga(sessao)
        await copiar_para_temporaria(
            sessao, dados.municipios, "_carga_municipios", TIPOS_MUNICIPIOS
        )
        sql_municipios = (
            SQL_MUNICIPIOS_ATUALIZA if fonte.atualiza_municipios else SQL_MUNICIPIOS_SO_NOVOS
        )
        n_municipios = await _executar(sessao, sql_municipios)

        await copiar_para_temporaria(sessao, validos, "_carga_fatos", TIPOS_FATOS)
        ausentes = (await sessao.execute(text(SQL_INDICADORES_FORA_DO_BANCO))).scalars().all()
        if ausentes:
            raise ErroDeCarga(
                f"Indicadores sem registro em dim_indicadores: {list(ausentes)}. "
                "Rode antes: python -m novos_fatores_violencia.etl.carregar --catalogo"
            )
        n_fatos = await _executar(sessao, SQL_FATOS)
        await sessao.commit()

    logger.info(
        "Fonte %s: %d municípios (%d inseridos ou alterados); %d valores (%d inseridos ou "
        "alterados); %d descartados por nulos.",
        nome,
        dados.municipios.height,
        n_municipios,
        validos.height,
        n_fatos,
        int(resumo.get_column("descartados").sum()),
    )
    for linha in resumo.iter_rows(named=True):
        logger.info(
            "  %-36s %d–%d  válidos %6d  descartados %5d",
            linha["cod_indicador"],
            linha["ano_inicial"],
            linha["ano_final"],
            linha["validos"],
            linha["descartados"],
        )


async def main(catalogo: bool, fontes: Sequence[str]) -> None:
    try:
        if catalogo:
            await carregar_catalogo()
        for nome in fontes:
            await carregar_fonte(nome)
    finally:
        await engine.dispose()


def _argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m novos_fatores_violencia.etl.carregar",
        description="Carga idempotente do catálogo e das fontes de dados brutos.",
    )
    parser.add_argument(
        "--catalogo",
        action="store_true",
        help="carrega dim_indicadores e dim_fatores_pca a partir de etl/catalogo.py",
    )
    parser.add_argument(
        "--fonte",
        action="append",
        default=[],
        choices=sorted(FONTES),
        help="fonte a carregar (pode repetir; a ordem é respeitada)",
    )
    args = parser.parse_args(argv)
    if not args.catalogo and not args.fonte:
        parser.error("informe --catalogo e/ou --fonte")
    return args


if __name__ == "__main__":
    argumentos = _argumentos()
    try:
        asyncio.run(main(argumentos.catalogo, argumentos.fonte))
    except ErroDeCarga as erro:
        raise SystemExit(f"Carga interrompida: {erro}") from None
