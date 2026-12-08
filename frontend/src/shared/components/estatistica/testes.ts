// Montagem das linhas da TabelaTestes a partir dos dicts de diagnóstico da API.
import type { LinhaTeste } from './Tabelas';

const H0_NORMAL = 'resíduos normais';

const NOMES_NORMALIDADE: Record<string, string> = {
  jarque_bera: 'Jarque-Bera',
  shapiro_wilk: 'Shapiro-Wilk',
  shapiro_francia: 'Shapiro-Francia',
};

/** Linhas de normalidade a partir do dict da API (jarque_bera, shapiro_wilk, shapiro_francia). */
export const linhasNormalidade = (testes: Record<string, { estatistica: number; p_valor: number }>, sufixo = '', h0 = H0_NORMAL): LinhaTeste[] =>
  Object.entries(testes).map(([nome, t]) => ({
    nome: `${NOMES_NORMALIDADE[nome] ?? nome}${sufixo}`,
    hipoteseNula: h0,
    estatistica: t.estatistica,
    p: t.p_valor,
  }));

interface Moran {
  estatistica_i: number;
  esperado: number;
  z: number | null;
  p_valor_normal: number | null;
  z_permutacao: number | null;
  p_valor_permutacao: number;
  n_permutacoes: number;
  inferencia: 'analitica' | 'permutacao';
}

/** Linha do I de Moran com a inferência de referência (analítica ou por permutação). */
export const linhaMoran = (nome: string, m: Moran): LinhaTeste => ({
  nome: `I de Moran, ${nome}`,
  hipoteseNula: 'sem autocorrelação espacial',
  estatistica: m.estatistica_i,
  p: m.inferencia === 'analitica' ? m.p_valor_normal : m.p_valor_permutacao,
});
