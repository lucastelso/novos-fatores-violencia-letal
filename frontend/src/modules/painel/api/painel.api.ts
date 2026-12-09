import { apiClient } from '../../../core/api/client';
import type { RespostaLista, RespostaObjeto } from '../schemas/comum.schema';
import type {
  EstatisticasIndicador,
  Indicador,
  IndicadorAgregado,
  Normalizacao,
  ParIndicadores,
  UnidadeAgrupamento,
  ValorMunicipio,
} from '../schemas/dashboard.schema';
import type { AjustePCA, AnoDisponivel, DetalheAjuste, DiagnosticoAjuste } from '../schemas/meta.schema';
import type {
  Comparacao,
  DetalheOtimizacaoRF,
  OtimizacaoRF,
  PayloadComparacao,
  PayloadSelecao,
  ResultadoSelecao,
  PayloadMultinivel,
  PayloadOLS,
  PayloadRF,
  ResultadoMultinivel,
  ResultadoOLS,
  ResultadoRF,
} from '../schemas/modelos.schema';

// Funções que chamam o backend, sempre via apiClient. O `signal` vem do React Query: quando
// a chave da consulta muda (outro filtro), a requisição anterior é cancelada e a resposta
// dela nunca chega à tela.

export const obterAnos = async (signal?: AbortSignal) =>
  (await apiClient.get<RespostaLista<AnoDisponivel>>('/meta/anos', { signal })).data.dados;

export const obterIndicadores = async (signal?: AbortSignal) =>
  (await apiClient.get<RespostaLista<Indicador>>('/dashboard/lista-indicadores', { signal })).data.dados;

export const obterEstatisticas = async (
  p: { indicador: string; unidade_agrupamento: 'uf' | 'regiao'; ano: number },
  signal?: AbortSignal,
) => (await apiClient.get<RespostaLista<EstatisticasIndicador>>('/dashboard/estatisticas-indicador', { params: p, signal })).data.dados;

export const obterAgregados = async (
  p: { unidade_agrupamento: UnidadeAgrupamento; pop_minima: number; ano: number },
  signal?: AbortSignal,
) => (await apiClient.get<RespostaLista<IndicadorAgregado>>('/dashboard/agregar-indicador', { params: p, signal })).data.dados;

export const obterComparacaoIndicadores = async (
  p: {
    indicador1: string;
    indicador2: string;
    unidade_agrupamento: UnidadeAgrupamento;
    ano: number;
    pop_minima: number;
    normalizacao: Normalizacao;
  },
  signal?: AbortSignal,
) => (await apiClient.get<RespostaLista<ParIndicadores>>('/dashboard/comparar-indicadores', { params: p, signal })).data.dados;

export const obterAjustes = async (signal?: AbortSignal) =>
  (await apiClient.get<RespostaLista<AjustePCA>>('/pca/ajustes', { signal })).data.dados;

export const obterDetalheAjuste = async (codAjuste: string, signal?: AbortSignal) =>
  (await apiClient.get<RespostaObjeto<DetalheAjuste>>(`/pca/ajustes/${encodeURIComponent(codAjuste)}`, { signal })).data.dados;

export const obterDiagnosticoAjuste = async (codAjuste: string, signal?: AbortSignal) =>
  (await apiClient.get<RespostaObjeto<DiagnosticoAjuste>>(`/pca/ajustes/${encodeURIComponent(codAjuste)}/diagnostico`, { signal })).data.dados;

export const calcularOLS = async (payload: PayloadOLS, signal?: AbortSignal) =>
  (await apiClient.post<RespostaObjeto<ResultadoOLS>>('/ml/regressao-linear', payload, { signal })).data.dados;

export const calcularMultinivel = async (payload: PayloadMultinivel, signal?: AbortSignal) =>
  (await apiClient.post<RespostaObjeto<ResultadoMultinivel>>('/ml/regressao-multinivel', payload, { signal })).data.dados;

export const calcularRandomForest = async (payload: PayloadRF, signal?: AbortSignal) =>
  (await apiClient.post<RespostaObjeto<ResultadoRF>>('/ml/random-forest', payload, { signal })).data.dados;

export const calcularComparacao = async (payload: PayloadComparacao, signal?: AbortSignal) =>
  (await apiClient.post<RespostaObjeto<Comparacao>>('/ml/comparacao-modelos', payload, { signal })).data.dados;

export const calcularSelecao = async (payload: PayloadSelecao, signal?: AbortSignal) =>
  (await apiClient.post<RespostaObjeto<ResultadoSelecao>>('/ml/selecao-variaveis', payload, { signal })).data.dados;

export const obterOtimizacoesRF = async (signal?: AbortSignal) =>
  (await apiClient.get<RespostaLista<OtimizacaoRF>>('/ml/random-forest/otimizacoes', { signal })).data.dados;

export const obterOtimizacaoRF = async (cod: string, signal?: AbortSignal) =>
  (await apiClient.get<RespostaObjeto<DetalheOtimizacaoRF>>(`/ml/random-forest/otimizacoes/${encodeURIComponent(cod)}`, { signal })).data.dados;

export const obterMapaIndicador = async (p: { indicador: string; ano: number }, signal?: AbortSignal) =>
  (await apiClient.get<RespostaLista<ValorMunicipio>>('/dashboard/mapa-indicador', { params: p, signal })).data.dados;
