"""
Workers CPU-bound: rodam em processo isolado (pool de core/process_pool.py).

CONTRATO de um worker (não negociável):
- função PURA: sem async, sem acesso ao BD, sem I/O de rede, sem estado global;
- argumentos e retorno picklable e enxutos (numpy, listas, dicts, floats), porque cruzam
  o IPC; não passar pl.DataFrame;
- não importar core/database, core/repository nem services;
- memória é escassa: evitar cópias desnecessárias de matrizes/listas grandes;
- o módulo precisa constar em MODULOS_DOS_WORKERS (core/process_pool.py).

Despacho (no service, nunca no router):
    resultado = await executar_no_pool(funcao, *args)
A rota que despacha trabalho pesado depende de `check_thread_capacity`.
"""
