import asyncio
import polars as pl
import polars.selectors as cs
from pathlib import Path
from sqlalchemy import insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from novos_fatores_violencia.core.database import AsyncSessionLocal, engine
from novos_fatores_violencia.core.logger import logger
from novos_fatores_violencia.models.indicadores import (
    DimensaoMunicipios, DimensaoIndicadores, FatoIndicadoresBrutos, Base
)


METADADOS_INDICADORES = [
        # ---------------- DEMOGRAFIA ----------------
        {"cod_indicador": "pop_total_residente", "nome_indicador": "População Total Residente", "explicacao_indicador": "Total de habitantes residentes no município.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "pop_rural_residente", "nome_indicador": "População Rural", "explicacao_indicador": "Habitantes residentes na zona rural.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "pop_urbana_residente", "nome_indicador": "População Urbana", "explicacao_indicador": "Habitantes residentes na zona urbana.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "pop_homem_residente", "nome_indicador": "População Masculina", "explicacao_indicador": "Total de habitantes do sexo masculino.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "pop_mulher_residente", "nome_indicador": "População Feminina", "explicacao_indicador": "Total de habitantes do sexo feminino.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "pop_cor_branca", "nome_indicador": "População Branca", "explicacao_indicador": "Habitantes autodeclarados de cor branca.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "pop_cor_negra", "nome_indicador": "População Negra", "explicacao_indicador": "Habitantes autodeclarados de cor preta ou parda.", "fonte_indicador": "IBGE"},
        {"cod_indicador": "esperanca_vida_nascer", "nome_indicador": "Esperança de Vida ao Nascer", "explicacao_indicador": "Número médio de anos que um recém-nascido espera viver.", "fonte_indicador": "IBGE/PNUD"},
        
        # ---------------- DESENVOLVIMENTO E DESIGUALDADE ----------------
        {"cod_indicador": "idhm", "nome_indicador": "Índice de Desenvolvimento Humano Municipal", "explicacao_indicador": "Medida sintética de longevidade, educação e renda.", "fonte_indicador": "PNUD/IPEA"},
        {"cod_indicador": "gini", "nome_indicador": "Índice de Gini", "explicacao_indicador": "Medida de desigualdade na distribuição da renda.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "theil", "nome_indicador": "Índice de Theil", "explicacao_indicador": "Medida de desigualdade de renda sensível a transferências na base da distribuição.", "fonte_indicador": "IBGE/PNUD"},
        
        # ---------------- EDUCAÇÃO ----------------
        {"cod_indicador": "analalfabetismo_15_anos", "nome_indicador": "Taxa de Analfabetismo (15+ anos)", "explicacao_indicador": "Percentual de pessoas com 15 anos ou mais que não sabem ler e escrever.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "ens_fund_25_anos_ou_mais", "nome_indicador": "Ensino Fundamental Completo (25+ anos)", "explicacao_indicador": "Percentual da população de 25 anos ou mais com ensino fundamental completo.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "ens_medio_25_anos_ou_mais", "nome_indicador": "Ensino Médio Completo (25+ anos)", "explicacao_indicador": "Percentual da população de 25 anos ou mais com ensino médio completo.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "ens_superior_25_anos_ou_mais", "nome_indicador": "Ensino Superior Completo (25+ anos)", "explicacao_indicador": "Percentual da população de 25 anos ou mais com ensino superior completo.", "fonte_indicador": "IBGE/PNUD"},
        
        # ---------------- INFRAESTRUTURA E SANEAMENTO ----------------
        {"cod_indicador": "pop_agua_encanada", "nome_indicador": "Acesso a Água Encanada", "explicacao_indicador": "Percentual da população em domicílios com água canalizada.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "agua_esgotamento_inadequados", "nome_indicador": "Água e Esgoto Inadequados", "explicacao_indicador": "Percentual da população com acesso inadequado a água e esgotamento sanitário.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "coleta_lixo", "nome_indicador": "Coleta de Lixo", "explicacao_indicador": "Percentual da população em domicílios com coleta de lixo.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "rede_esgoto", "nome_indicador": "Rede de Esgoto", "explicacao_indicador": "Percentual da população em domicílios ligados à rede geral de esgoto ou pluvial.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "energia_electrica", "nome_indicador": "Energia Elétrica", "explicacao_indicador": "Percentual da população em domicílios com acesso a energia elétrica.", "fonte_indicador": "IBGE/PNUD"},
        
        # ---------------- RENDA E POBREZA ----------------
        {"cod_indicador": "renda_percapita", "nome_indicador": "Renda Domiciliar Per Capita", "explicacao_indicador": "Renda média mensal por habitante.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "renda_percapita_5_mais_pobre", "nome_indicador": "Renda do 5º Mais Pobre (1º Quinto)", "explicacao_indicador": "Renda per capita média dos 20% mais pobres da população.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "renda_percapita_2_quinto_mais_pobre", "nome_indicador": "Renda do 2º Quinto Mais Pobre", "explicacao_indicador": "Renda per capita média do 2º quinto (20% a 40%) mais pobre da população.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "renda_percapita_3_quinto_mais_pobre", "nome_indicador": "Renda do 3º Quinto Mais Pobre", "explicacao_indicador": "Renda per capita média do 3º quinto (40% a 60%) da distribuição.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "renda_percapita_4_quinto_mais_pobre", "nome_indicador": "Renda do 4º Quinto Mais Pobre", "explicacao_indicador": "Renda per capita média do 4º quinto (60% a 80%) da distribuição.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "renda_top_10_porcento_maior_renda", "nome_indicador": "Renda dos 10% Mais Ricos", "explicacao_indicador": "Fração da renda total apropriada pelos 10% mais ricos.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "renda_40_porcento_mais_pobre", "nome_indicador": "Renda dos 40% Mais Pobres", "explicacao_indicador": "Fração da renda total apropriada pelos 40% mais pobres.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "prop_extrem_pobres", "nome_indicador": "Proporção de Extrema Pobreza", "explicacao_indicador": "Percentual de indivíduos com renda domiciliar per capita abaixo da linha de extrema pobreza.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "prop_pobres", "nome_indicador": "Proporção de Pobreza", "explicacao_indicador": "Percentual de indivíduos com renda domiciliar per capita abaixo da linha de pobreza.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "prop_vulneraveis_pobreza", "nome_indicador": "Vulneráveis à Pobreza", "explicacao_indicador": "Percentual de indivíduos com renda domiciliar per capita inferior a meia salário mínimo (vulneráveis).", "fonte_indicador": "IBGE/PNUD"},
        
        # ---------------- TRABALHO E EMPREGO ----------------
        {"cod_indicador": "pop_econ_ativa", "nome_indicador": "População Economicamente Ativa (PEA)", "explicacao_indicador": "Total da população inserida ou buscando inserção no mercado de trabalho.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "formal_trab", "nome_indicador": "Trabalho Formal", "explicacao_indicador": "Proporção de indivíduos ocupados com vínculo formal de trabalho.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "pop_ocup_fund_completo", "nome_indicador": "População Ocupada com Fundamental", "explicacao_indicador": "Trabalhadores com ensino fundamental completo.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "pop_ocup_medio_completo", "nome_indicador": "População Ocupada com Ensino Médio", "explicacao_indicador": "Trabalhadores com ensino médio completo.", "fonte_indicador": "IBGE/PNUD"},
        {"cod_indicador": "taxa_desocup_18_mais", "nome_indicador": "Taxa de Desocupação (18+ anos)", "explicacao_indicador": "Percentual da força de trabalho com 18 anos ou mais na condição de desocupada.", "fonte_indicador": "IBGE/PNUD"},
        
        # ---------------- SEGURANÇA E VIOLÊNCIA LETHAL ----------------
        {"cod_indicador": "homicidios_datasus", "nome_indicador": "Total de Homicídios", "explicacao_indicador": "Número absoluto de óbitos por agressão.", "fonte_indicador": "DATASUS"},
        {"cod_indicador": "homicidios_feminino", "nome_indicador": "Homicídios de Mulheres", "explicacao_indicador": "Óbitos femininos por agressão.", "fonte_indicador": "DATASUS"},
        {"cod_indicador": "homicidios_masculino", "nome_indicador": "Homicídios de Homens", "explicacao_indicador": "Óbitos masculinos por agressão.", "fonte_indicador": "DATASUS"},
        {"cod_indicador": "homicidios_15_29_anos_datasus", "nome_indicador": "Homicídios de Jovens (15 a 29 anos)", "explicacao_indicador": "Óbitos por agressão na faixa etária de 15 a 29 anos.", "fonte_indicador": "DATASUS"},
        {"cod_indicador": "homicidios_masculino_15_29_anos", "nome_indicador": "Homicídios de Jovens do Sexo Masculino", "explicacao_indicador": "Óbitos por agressão de homens na faixa etária de 15 a 29 anos.", "fonte_indicador": "DATASUS"},
        {"cod_indicador": "taxa_violencia", "nome_indicador": "Taxa de Violência Letal Urbana", "explicacao_indicador": "Taxa de Mortes Violentas Intencionais (MVI) padronizada por 100.000 habitantes.", "fonte_indicador": "IPEA/FBSP"}
        ]

async def carregar_dimensao_municipios(df_raw: pl.DataFrame):
    """Extrai municípios únicos do Parquet e faz Upsert no DB."""
    logger.info("Processando Dimensão de Municípios...")
    
    # Extrai valores únicos e força o tipo correto
    df_mun = df_raw.select([
        pl.col("cod_municipio").cast(pl.Int32).alias("cod_ibge"),
        pl.col("municipio").alias("nome_municipio"),
        pl.col("uf"),
        pl.col("regiao")
    ]).unique(subset=["cod_ibge"])

    registros = df_mun.to_dicts()

    async with AsyncSessionLocal() as session:
        stmt = pg_insert(DimensaoMunicipios).values(registros).on_conflict_do_nothing(
            index_elements=['cod_ibge']
        )
        await session.execute(stmt)
        await session.commit()
    logger.info(f"{len(registros)} municípios processados.")

async def carregar_dimensao_indicadores():
    """Insere os metadados fixos definidos no dicionário."""
    logger.info("Processando Dimensão de Indicadores...")
    
    # Injetando um id_ipea provisório ("LEGADO_X") para respeitar a constraint UNIQUE
    registros = []
    for idx, ind in enumerate(METADADOS_INDICADORES):
        ind_copy = ind.copy()
        ind_copy["id_ipea"] = f"LEGADO_{idx}"
        registros.append(ind_copy)

    async with AsyncSessionLocal() as session:
        stmt = pg_insert(DimensaoIndicadores).values(registros).on_conflict_do_nothing(
            index_elements=['cod_indicador']
        )
        await session.execute(stmt)
        await session.commit()
    logger.info(f"{len(registros)} indicadores processados.")

async def carregar_fatos(df_final: pl.DataFrame):
    """Mapeia as chaves primárias via Join em memória e faz o executemany massivo."""
    logger.info("Iniciando mapeamento e carga da Tabela Fato...")
    
    async with AsyncSessionLocal() as session:
        # Mapeamentos do banco para a RAM
        query_mun = await session.execute(select(DimensaoMunicipios.id_dim_municipio, DimensaoMunicipios.cod_ibge))
        map_mun = pl.DataFrame(query_mun.fetchall(), schema=["id_dim_municipio", "cod_municipio"], orient="row")
        map_mun = map_mun.with_columns(pl.col("cod_municipio").cast(pl.Int32))

        query_ind = await session.execute(select(DimensaoIndicadores.id_dim_indicador, DimensaoIndicadores.cod_indicador))
        map_ind = pl.DataFrame(query_ind.fetchall(), schema=["id_dim_indicador", "cod_indicador"])

    # Joinsno Polars (Mapeamento Relacional)
    df_fatos = df_final.with_columns([
        pl.col("cod_municipio").cast(pl.Int32)
    ])
    df_fatos = df_fatos.join(map_mun, on="cod_municipio", how="inner")
    df_fatos = df_fatos.join(map_ind, on="cod_indicador", how="inner")

    # Remover nulos e forçar tipagem exata
    df_fatos = df_fatos.drop_nulls(subset=["valor_indicador"])
    
    df_fatos = df_fatos.with_columns([
        pl.col("id_dim_municipio").cast(pl.Int32), 
        pl.col("id_dim_indicador").cast(pl.Int32), 
        pl.col("ano_referencia").cast(pl.Int16), 
        pl.col("valor_indicador").cast(pl.Float64)
    ])

    # Filtra apenas as colunas que pertencem à tabela fato
    registros_fato = df_fatos.select([
        "id_dim_municipio", 
        "id_dim_indicador", 
        "ano_referencia", 
        "valor_indicador"
    ]).to_dicts()

    # Statement BASE compilado apenas UMA vez (Sem o .values()!)
    stmt = pg_insert(FatoIndicadoresBrutos).on_conflict_do_nothing(
        index_elements=['ano_referencia', 'id_dim_municipio', 'id_dim_indicador']
    )

    logger.info(f"Gravando {len(registros_fato)} registros na FatoIndicadoresBrutos usando executemany...")
    
    # Bulk Insert via Executemany
    chunk_size = 20000
    for i in range(0, len(registros_fato), chunk_size):
        lote = registros_fato[i : i + chunk_size]
        
        async with AsyncSessionLocal() as session:
            # Passando o lote como segundo argumento dispara o modo executemany de alta performance
            await session.execute(stmt, lote)
            await session.commit()
            
            logger.debug(f"Lote processado ({(i + len(lote))} / {len(registros_fato)}).")
            
    logger.info("Carga concluída com absoluto sucesso.")

async def main():
    caminho_parquet = Path(__file__).resolve().parent.parent / "dados_legado" / "base_de_dados_completa.parquet"

    df_raw = pl.read_parquet(source=caminho_parquet)

    logger.info("Verificando e criando estrutura das tabelas no PostgreSQL...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    map_columns = {
        'COD':"cod_municipio",
        "REGIAO":"regiao",
        "UF":"uf",
        "MUNICIPIO":"municipio",
        "POP_TOTAL_RESIDENTE":"pop_total_residente",
        "POP_RURAL_RESIDENTE":"pop_rural_residente",
        "POP_URBANA_RESIDENTE":"pop_urbana_residente",
        "POP_HOMEM_RESIDENTE":"pop_homem_residente",
        "POP_MULHER_RESIDENTE":"pop_mulher_residente",
        "POP_COR_BRANCA":"pop_cor_branca",
        "POP_COR_NEGRA":"pop_cor_negra",
        "IDHM_2010":"idhm",
        "GINI_2010":"gini",
        "THEIL_2010":"theil",
        "ESPERANCA_VIDA_NASCER":"esperanca_vida_nascer",
        "ANALFABETISMO_15_ANOS":"analalfabetismo_15_anos",
        "ENS_FUND_25_ANOS_OU_MAIS":"ens_fund_25_anos_ou_mais",
        "ENS_MEDIO_25_ANOS_OU_MAIS":"ens_medio_25_anos_ou_mais",
        "ENS_SUPERIOR_25_ANOS_OU_MAIS":"ens_superior_25_anos_ou_mais",
        "POP_AGUA_ENCANADA":"pop_agua_encanada",
        "AGUA-ESGOTAMENTO_INADEQUADOS":"agua_esgotamento_inadequados",
        "COLETA_LIXO":"coleta_lixo",
        "REDE_ESGOTO":"rede_esgoto",
        "ENERGIA_ELETRICA":"energia_electrica",
        "RENDA_PERCAPITA":"renda_percapita",
        "RENDA_PERCAPITA_5_MAIS_POBRE":"renda_percapita_5_mais_pobre",
        "RENDA_PERCAPITA_2°_QUINTO_MAIS_POBRE":"renda_percapita_2_quinto_mais_pobre",
        "RENDA_PERCAPITA_3°_QUINTO_MAIS_POBRE":"renda_percapita_3_quinto_mais_pobre",
        "RENDA_PERCAPITA_4°_QUINTO_MAIS_POBRE":"renda_percapita_4_quinto_mais_pobre",
        "PROP_EXTREM_POBRES":"prop_extrem_pobres",
        "PROP_POBRES":"prop_pobres",
        "PROP_VULNERAVEIS_POBREZA":"prop_vulneraveis_pobreza",
        "RENDA_TOP_10_PORCENTO_MAIOR_RENDA":"renda_top_10_porcento_maior_renda",
        "RENDA_40_PORCENTO_MAIS_POBRE":"renda_40_porcento_mais_pobre",
        "HOMICIDIOS_DATASUS":"homicidios_datasus",
        "HOMICIDIOS_FEMININO":"homicidios_feminino",
        "HOMICIDIOS_MASCULINO":"homicidios_masculino",
        "HOMICIDIOS_15_29_ANOS_DATASUS":"homicidios_15_29_anos_datasus",
        "HOMICIDIOS_MASCULINO_15_29_ANOS":"homicidios_masculino_15_29_anos",
        "POP_ECON_ATIVA":"pop_econ_ativa",
        "FORMAL_TRAB":"formal_trab",
        "POP_OCUP_FUND_COMPLETO":"pop_ocup_fund_completo",
        "POP_OCUP_MEDIO_COMPLETO":"pop_ocup_medio_completo",
        "TAXA_DESOCUP_18_MAIS":"taxa_desocup_18_mais",
        "TAXA_VIOLENCIA":"taxa_violencia"
    }

    # Rename explicitamente para criar um DataFrame de base consistente
    df_base = df_raw.rename(map_columns)

    df_final = (
        df_base.unpivot(
            index=["cod_municipio"],
            on=cs.exclude(["cod_municipio", "regiao", "uf", "municipio"]),
            variable_name="cod_indicador",
            value_name="valor_indicador"
        )
        .with_columns(
            pl.lit(2010, dtype=pl.Int16).alias("ano_referencia")
        )
    )
        
    await carregar_dimensao_municipios(df_base)
    await carregar_dimensao_indicadores()
    await carregar_fatos(df_final)

if __name__ == "__main__":
    asyncio.run(main())