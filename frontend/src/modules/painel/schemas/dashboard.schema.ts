// GET /dashboard/* (schemas/schema_dashboard.py)

export type UnidadeAgrupamento = 'municipio' | 'uf' | 'regiao';
export type Normalizacao = 'nenhuma' | 'log' | 'zscore';

export interface Indicador {
  cod_indicador: string;
  nome_indicador: string;
  explicacao_indicador: string | null;
  fonte_indicador: string | null;
}

export interface IndicadorAgregado {
  unidade: string;
  uf: string | null;
  cod_ibge: number | null;
  cod_indicador: string;
  nome_indicador: string;
  valor_agregado: number;
}

// GET /dashboard/mapa-indicador
export interface ValorMunicipio {
  cod_ibge: number;
  valor: number;
  populacao: number | null;
}

export interface ParIndicadores {
  unidade: string;
  valor_indicador_1: number;
  valor_indicador_2: number;
}

export interface EstatisticasIndicador {
  unidade: string;
  nome_indicador: string;
  minimo: number | null;
  q1: number | null;
  mediana: number | null;
  q3: number | null;
  maximo: number | null;
  media: number | null;
  variancia: number | null;
  desvio_padrao: number | null;
}
