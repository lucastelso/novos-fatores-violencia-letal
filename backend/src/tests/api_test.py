import asyncio
from novos_fatores_violencia.services.api_ipea import IpeaAPI
from novos_fatores_violencia.core.logger import logger

async def main(teste_1: bool, teste_2: bool, teste_3: bool):
    logger.info("Iniciando testes unificados da IpeaAPI...")
    api = IpeaAPI(timeout=20)
    
    # ---------------------------------------------------------
    # TESTE 1: Busca de Metadados em Lote (Polars Client-Side)
    # ---------------------------------------------------------
    logger.info("--- TESTE 1: Busca de Metadados Filtrados ---")
    logger.info("Parâmetros: keyword='renda', fonte='IBGE', periodicidade='Anual'")
    
    df_metadados = await api.get_metadados(
        keyword="taxa desemprego",
        apenas_ativas=True
    )
    
    if not df_metadados.is_empty():
        logger.info(f"Sucesso! Encontradas {df_metadados.height} séries.")
        # Mostra as primeiras linhas para confirmar as colunas renomeadas
        print(df_metadados.head(3))
    else:
        logger.warning("Nenhum metadado encontrado no Teste 1.")

    print("\n" + "="*60 + "\n")

    serie_teste = "MTE12_SALMIN12" # Salário Mínimo

    # ---------------------------------------------------------
    # TESTE 2: Busca de Metadado Específico (Dicionário SQLAlchemy)
    # ---------------------------------------------------------
    logger.info(f"--- TESTE 2: Metadado Específico ({serie_teste}) ---")
    
    dict_metadado = await api.get_metadado_serie(serie_teste)
    
    if dict_metadado:
        logger.info("Dicionário extraído com sucesso:")
        for key, value in dict_metadado.items():
            # Truncando a explicação apenas para não poluir o terminal visualmente
            val_print = str(value)[:100] + "..." if len(str(value)) > 100 else value
            print(f"  -> {key}: {val_print}")
    else:
        logger.warning("Nenhum dicionário retornado no Teste 2.")

    print("\n" + "="*60 + "\n")

    # ---------------------------------------------------------
    # TESTE 3: Busca de Valores (Com e Sem Filtro de Ano)
    # ---------------------------------------------------------
    logger.info(f"--- TESTE 3: Valores da Série ({serie_teste}) ---")
    
    logger.info("Buscando a série completa (todos os anos)...")
    df_completo = await api.get_series(serie_teste)
    
    if not df_completo.is_empty():
        logger.info(f"Total de registros brutos: {df_completo.height}")
        print(df_completo.head(3))
    else:
        logger.warning("Falha ao buscar a série completa.")
    
    print("-" * 30)

    ano_alvo = 2022
    logger.info(f"Buscando a série filtrada apenas para o ano de {ano_alvo}...")
    df_2022 = await api.get_series(serie_teste, ano=ano_alvo)
    
    if not df_2022.is_empty():
        logger.info(f"Total de registros filtrados: {df_2022.height}")
        print(df_2022)
    else:
        logger.warning(f"Série não possui dados para o ano {ano_alvo}.")

    print("\n" + "="*60 + "\n")
    logger.info("Bateria de testes finalizada!")

if __name__ == "__main__":
    asyncio.run(main())