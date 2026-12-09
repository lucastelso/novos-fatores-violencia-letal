// Montagem das linhas da TabelaTestes a partir dos dicts de diagnóstico da API.
import type { ChaveAjuda } from '../../ajuda/glossario';
import type { LinhaTeste } from './Tabelas';

const H0_NORMAL = 'resíduos normais';

const NOMES_NORMALIDADE: Record<string, [string, ChaveAjuda]> = {
  jarque_bera: ['Jarque-Bera', 'jarque_bera'],
  shapiro_wilk: ['Shapiro-Wilk', 'shapiro_wilk'],
  shapiro_francia: ['Shapiro-Francia', 'shapiro_francia'],
};

/** Linhas de normalidade a partir do dict da API (jarque_bera, shapiro_wilk, shapiro_francia). */
export const linhasNormalidade = (testes: Record<string, { estatistica: number; p_valor: number }>, sufixo = '', h0 = H0_NORMAL): LinhaTeste[] =>
  Object.entries(testes).map(([nome, t]) => ({
    nome: `${NOMES_NORMALIDADE[nome]?.[0] ?? nome}${sufixo}`,
    hipoteseNula: h0,
    estatistica: t.estatistica,
    p: t.p_valor,
    ajuda: NOMES_NORMALIDADE[nome]?.[1],
  }));

interface Moran {
  estatistica_i: number;
  p_valor_normal: number | null;
  p_valor_permutacao: number;
  inferencia: 'analitica' | 'permutacao';
}

/** Linha do I de Moran com a inferência de referência (analítica ou por permutação). */
export const linhaMoran = (nome: string, m: Moran): LinhaTeste => ({
  nome: `I de Moran, ${nome}`,
  hipoteseNula: 'sem autocorrelação espacial',
  estatistica: m.estatistica_i,
  p: m.inferencia === 'analitica' ? m.p_valor_normal : m.p_valor_permutacao,
  ajuda: 'moran',
});

/** Linha do Breusch-Pagan. */
export const linhaBreuschPagan = (t: { estatistica: number; p_valor: number }): LinhaTeste => ({
  nome: 'Breusch-Pagan',
  hipoteseNula: 'variância constante',
  estatistica: t.estatistica,
  p: t.p_valor,
  ajuda: 'breusch_pagan',
});
