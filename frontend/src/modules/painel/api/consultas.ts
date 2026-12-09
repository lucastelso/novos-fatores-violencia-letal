import { keepPreviousData, useQueries, useQuery } from '@tanstack/react-query';
import * as api from './painel.api';
import type { Normalizacao, UnidadeAgrupamento } from '../schemas/dashboard.schema';
import type { PayloadComparacao, PayloadMultinivel, PayloadOLS, PayloadRF, PayloadSelecao } from '../schemas/modelos.schema';

// Consultas do painel. Regras contra corrida e inconsistência:
// - a chave tem TODOS os parâmetros da chamada, e o `signal` vai até o axios: trocar um
//   filtro cancela a requisição anterior;
// - `keepPreviousData` mantém o resultado anterior na tela (sob o overlay de carregamento)
//   enquanto o novo chega, sem piscar;
// - cada resultado carrega os `parametros` com que foi pedido, e a tela rotula gráficos e
//   tabelas por eles, nunca pelo filtro atual: um dado nunca aparece com o título de outro.

export interface ComParametros<P, T> {
  parametros: P;
  dados: T;
}

const comParametros = async <P, T>(parametros: P, carregar: Promise<T>): Promise<ComParametros<P, T>> => ({
  parametros,
  dados: await carregar,
});

export const useAnos = () => useQuery({ queryKey: ['meta', 'anos'], queryFn: ({ signal }) => api.obterAnos(signal) });

export const useIndicadores = () =>
  useQuery({ queryKey: ['dashboard', 'indicadores'], queryFn: ({ signal }) => api.obterIndicadores(signal) });

export const useAjustes = () => useQuery({ queryKey: ['pca', 'ajustes'], queryFn: ({ signal }) => api.obterAjustes(signal) });

export interface ParamsEstatisticas {
  indicador: string;
  unidade_agrupamento: 'uf' | 'regiao';
  ano: number;
}

export const useEstatisticas = (p: ParamsEstatisticas) =>
  useQuery({
    queryKey: ['dashboard', 'estatisticas', p.indicador, p.unidade_agrupamento, p.ano],
    queryFn: ({ signal }) => comParametros(p, api.obterEstatisticas(p, signal)),
    placeholderData: keepPreviousData,
  });

/** Uma consulta por ano (o backend agrega um ano por vez); resultados na ordem de `anos`. */
export const useSerieEstatisticas = (indicador: string, unidade: 'uf' | 'regiao', anos: number[]) =>
  useQueries({
    queries: anos.map(ano => ({
      queryKey: ['dashboard', 'estatisticas', indicador, unidade, ano],
      queryFn: ({ signal }: { signal: AbortSignal }) =>
        comParametros({ indicador, unidade_agrupamento: unidade, ano }, api.obterEstatisticas({ indicador, unidade_agrupamento: unidade, ano }, signal)),
    })),
  });

export interface ParamsAgregados {
  unidade_agrupamento: UnidadeAgrupamento;
  pop_minima: number;
  ano: number;
}

export const useAgregados = (p: ParamsAgregados) =>
  useQuery({
    queryKey: ['dashboard', 'agregados', p.unidade_agrupamento, p.pop_minima, p.ano],
    queryFn: ({ signal }) => comParametros(p, api.obterAgregados(p, signal)),
    placeholderData: keepPreviousData,
  });

export interface ParamsComparacaoIndicadores {
  indicador1: string;
  indicador2: string;
  unidade_agrupamento: UnidadeAgrupamento;
  ano: number;
  pop_minima: number;
  normalizacao: Normalizacao;
}

export const useComparacaoIndicadores = (p: ParamsComparacaoIndicadores) =>
  useQuery({
    queryKey: ['dashboard', 'comparar', p.indicador1, p.indicador2, p.unidade_agrupamento, p.ano, p.pop_minima, p.normalizacao],
    queryFn: ({ signal }) => comParametros(p, api.obterComparacaoIndicadores(p, signal)),
    placeholderData: keepPreviousData,
  });

export const useDetalheAjuste = (codAjuste: string | null) =>
  useQuery({
    queryKey: ['pca', 'ajuste', codAjuste],
    queryFn: ({ signal }) => api.obterDetalheAjuste(codAjuste ?? '', signal),
    enabled: codAjuste !== null,
    placeholderData: keepPreviousData,
  });

export const useDiagnosticoAjuste = (codAjuste: string | null) =>
  useQuery({
    queryKey: ['pca', 'diagnostico', codAjuste],
    queryFn: ({ signal }) => comParametros({ codAjuste }, api.obterDiagnosticoAjuste(codAjuste ?? '', signal)),
    enabled: codAjuste !== null,
    placeholderData: keepPreviousData,
  });

// Modelos: POST de cálculo (idempotente e cacheado no backend pelo payload); o payload
// inteiro é a chave e volta junto com o resultado.
export const useOLS = (payload: PayloadOLS, ativo: boolean) =>
  useQuery({
    queryKey: ['ml', 'ols', payload],
    queryFn: ({ signal }) => comParametros(payload, api.calcularOLS(payload, signal)),
    enabled: ativo,
    placeholderData: keepPreviousData,
  });

export const useMultinivel = (payload: PayloadMultinivel, ativo: boolean) =>
  useQuery({
    queryKey: ['ml', 'multinivel', payload],
    queryFn: ({ signal }) => comParametros(payload, api.calcularMultinivel(payload, signal)),
    enabled: ativo,
    placeholderData: keepPreviousData,
  });

export const useRandomForest = (payload: PayloadRF, ativo: boolean) =>
  useQuery({
    queryKey: ['ml', 'rf', payload],
    queryFn: ({ signal }) => comParametros(payload, api.calcularRandomForest(payload, signal)),
    enabled: ativo,
    placeholderData: keepPreviousData,
  });

export const useComparacaoModelos = (payload: PayloadComparacao, ativo: boolean) =>
  useQuery({
    queryKey: ['ml', 'comparacao', payload],
    queryFn: ({ signal }) => comParametros(payload, api.calcularComparacao(payload, signal)),
    enabled: ativo,
    placeholderData: keepPreviousData,
  });

export const useSelecao = (payload: PayloadSelecao, ativo: boolean) =>
  useQuery({
    queryKey: ['ml', 'selecao', payload],
    queryFn: ({ signal }) => comParametros(payload, api.calcularSelecao(payload, signal)),
    enabled: ativo,
    placeholderData: keepPreviousData,
  });

export const useOtimizacoesRF = () =>
  useQuery({ queryKey: ['ml', 'rf', 'otimizacoes'], queryFn: ({ signal }) => api.obterOtimizacoesRF(signal) });

export const useOtimizacaoRF = (cod: string | null) =>
  useQuery({
    queryKey: ['ml', 'rf', 'otimizacao', cod],
    queryFn: ({ signal }) => api.obterOtimizacaoRF(cod ?? '', signal),
    enabled: cod !== null,
  });

export interface ParamsMapa {
  indicador: string;
  ano: number;
}

export const useMapaIndicador = (p: ParamsMapa) =>
  useQuery({
    queryKey: ['dashboard', 'mapa', p.indicador, p.ano],
    queryFn: ({ signal }) => comParametros(p, api.obterMapaIndicador(p, signal)),
    placeholderData: keepPreviousData,
  });
