// Construtores de options do ECharts reutilizados pelas telas. Funções puras (o componente
// memoriza com useMemo); cores de cromo vêm do tema registrado (Grafico.tsx).
import type { EChartsCoreOption } from 'echarts/core';
import { COR_REGIAO, REGIOES, SIMBOLO_REGIAO, type Regiao } from '../regioes';
import { fmt } from '../utils/formatadores';
import { NEUTRO, SERIES, eixoValor, escaparHtml, legendaPadrao, tituloTooltipHtml, tooltipBase, type ParametroEcharts } from './temaEcharts';

export interface PontoXY {
  x: number;
  y: number;
  rotulo: string;
  regiao?: Regiao | null;
}

type DadoPonto = [number, number, string];

const ERRO = '#64748b';

const tooltipPonto = (nomeX: string, nomeY: string) => ({
  trigger: 'item' as const,
  ...tooltipBase(),
  formatter: (p: ParametroEcharts<DadoPonto>) =>
    Array.isArray(p.data)
      ? `${tituloTooltipHtml(p.data[2])}${escaparHtml(nomeX)}: <b>${fmt(p.data[0], 2)}</b><br/>${escaparHtml(nomeY)}: <b>${fmt(p.data[1], 2)}</b>`
      : '',
});

/** Séries de pontos: uma só (cor única) ou uma por região (cor e forma), com legenda. */
function seriesDePontos(pontos: PontoXY[], porRegiao: boolean, tamanho: number): object[] {
  const serie = (nome: string, dados: PontoXY[], cor: string, simbolo = 'circle') => ({
    type: 'scatter',
    name: nome,
    data: dados.map(p => [p.x, p.y, p.rotulo]),
    symbol: simbolo,
    symbolSize: tamanho,
    itemStyle: { color: cor, opacity: 0.85 },
    z: 2,
  });
  if (!porRegiao) return [serie('Municípios', pontos, SERIES[0])];
  const series = REGIOES.filter(r => pontos.some(p => p.regiao === r)).map(r =>
    serie(r, pontos.filter(p => p.regiao === r), COR_REGIAO[r], SIMBOLO_REGIAO[r]),
  );
  const sem = pontos.filter(p => !p.regiao);
  return sem.length ? [...series, serie('Sem região', sem, NEUTRO)] : series;
}

interface OpcoesDispersao {
  nomeX: string;
  nomeY: string;
  porRegiao?: boolean;
  /** Reta y = x e a mesma escala nos dois eixos (observado × previsto). */
  identidade?: boolean;
  tamanho?: number;
}

export function opcaoDispersao(pontos: PontoXY[], { nomeX, nomeY, porRegiao = false, identidade = false, tamanho = 8 }: OpcoesDispersao): EChartsCoreOption {
  let limites: { min: number; max: number } | undefined;
  if (identidade && pontos.length) {
    const valores = pontos.flatMap(p => [p.x, p.y]);
    const minimo = Math.min(...valores);
    const maximo = Math.max(...valores);
    const passo = maximo > 50 ? 20 : maximo > 10 ? 5 : 1;
    limites = { min: minimo >= 0 ? 0 : Math.floor(minimo / passo) * passo, max: Math.ceil(maximo / passo) * passo };
  }
  const series = seriesDePontos(pontos, porRegiao, tamanho);
  return {
    animation: false,
    grid: { left: 56, right: 20, top: porRegiao ? 36 : 20, bottom: 48 },
    legend: porRegiao ? legendaPadrao() : undefined,
    tooltip: tooltipPonto(nomeX, nomeY),
    xAxis: eixoValor(nomeX, { nameGap: 28, ...(limites ? { ...limites, scale: false } : {}) }),
    yAxis: eixoValor(nomeY, { nameGap: 40, ...(limites ? { ...limites, scale: false } : {}) }),
    series: limites
      ? [
          {
            type: 'line',
            name: 'Identidade (y = ŷ)',
            data: [[limites.min, limites.min], [limites.max, limites.max]],
            showSymbol: false,
            silent: true,
            lineStyle: { color: NEUTRO, width: 1.5 },
            z: 1,
          },
          ...series,
        ]
      : series,
  };
}

/**
 * y (observado) × ŷ (previsto) com a reta identidade (45°): pontos sobre a reta são
 * previsões perfeitas. Os eixos têm a mesma escala para a reta ficar a 45°.
 */
export const opcaoObservadoPrevisto = (pontos: PontoXY[], porRegiao = false): EChartsCoreOption =>
  opcaoDispersao(pontos, { nomeX: 'Previsto (ŷ)', nomeY: 'Observado (y)', identidade: true, porRegiao });

/** Resíduos × ajustados, com a linha do zero (padrões em funil indicam heterocedasticidade). */
export function opcaoResiduos(pontos: PontoXY[], porRegiao = false): EChartsCoreOption {
  const opcao = opcaoDispersao(pontos, { nomeX: 'Ajustado', nomeY: 'Resíduo', porRegiao, tamanho: 7 });
  const series = opcao.series as Record<string, unknown>[];
  series[0] = {
    ...series[0],
    markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: NEUTRO, type: 'solid', width: 1.5 }, data: [{ yAxis: 0 }] },
  };
  return opcao;
}

/** Q-Q dos resíduos contra a normal, com a reta de referência média + dp · quantil. */
export function opcaoQQ(pontos: { teorico: number; observado: number }[]): EChartsCoreOption {
  const obs = pontos.map(p => p.observado);
  const media = obs.reduce((a, b) => a + b, 0) / Math.max(obs.length, 1);
  const dp = Math.sqrt(obs.reduce((a, b) => a + (b - media) ** 2, 0) / Math.max(obs.length - 1, 1));
  const teoricos = pontos.map(p => p.teorico);
  const [tMin, tMax] = [Math.min(...teoricos), Math.max(...teoricos)];
  return {
    animation: false,
    grid: { left: 56, right: 20, top: 20, bottom: 48 },
    tooltip: tooltipPonto('Quantil teórico', 'Resíduo'),
    xAxis: eixoValor('Quantil teórico da normal', { nameGap: 28 }),
    yAxis: eixoValor('Resíduo ordenado', { nameGap: 40 }),
    series: [
      { type: 'line', data: [[tMin, media + dp * tMin], [tMax, media + dp * tMax]], showSymbol: false, silent: true, lineStyle: { color: NEUTRO, width: 1.5 } },
      { type: 'scatter', data: pontos.map(p => [p.teorico, p.observado, '']), symbolSize: 6, itemStyle: { color: SERIES[0], opacity: 0.85 } },
    ],
  };
}

export interface SerieComErro {
  nome: string;
  cor: string;
  /** Um valor por categoria; null = a categoria não pertence a esta série. */
  valores: (number | null)[];
  erros: (number | null)[];
}

/**
 * Barras horizontais com barra de erro (± erro). Cada categoria tem no máximo uma série
 * não nula (as séries se sobrepõem na mesma posição, `barGap: -100%`), para a barra de
 * erro ficar centrada na barra.
 */
export function opcaoBarrasComErro(
  categorias: string[],
  series: SerieComErro[],
  nomeValor: string,
  formatar: (v: number) => string,
  limites?: { min: number; max: number },
): EChartsCoreOption {
  const erroDe = (s: SerieComErro) =>
    s.valores.flatMap((v, i) => {
      const e = s.erros[i];
      return v === null || e === null ? [] : [[v - e, i], [v + e, i], '-'];
    });
  return {
    animation: false,
    grid: { left: 200, right: 40, top: series.length > 1 ? 32 : 12, bottom: 40 },
    legend: series.length > 1 ? { ...legendaPadrao(), data: series.map(s => s.nome) } : undefined,
    tooltip: {
      trigger: 'item',
      ...tooltipBase(),
      formatter: (p: { seriesType: string; seriesName: string; dataIndex: number; value: number }) => {
        if (p.seriesType !== 'bar') return '';
        const erro = series.find(s => s.nome === p.seriesName)?.erros[p.dataIndex];
        return `${tituloTooltipHtml(categorias[p.dataIndex])}${escaparHtml(nomeValor)}: <b>${formatar(p.value)}</b>${erro !== null && erro !== undefined ? ` ± ${formatar(erro)}` : ''}`;
      },
    },
    xAxis: eixoValor(nomeValor, { nameGap: 26, ...(limites ? { ...limites, scale: false } : {}) }),
    yAxis: { type: 'category', data: categorias, inverse: true, axisLabel: { fontSize: 11, interval: 0 }, axisTick: { show: false } },
    series: [
      ...series.map(s => ({ type: 'bar', name: s.nome, data: s.valores, barGap: '-100%', barWidth: '55%', itemStyle: { color: s.cor, borderRadius: [0, 4, 4, 0] } })),
      ...series.map(s => ({ type: 'line', name: `${s.nome} (erro)`, data: erroDe(s), showSymbol: false, silent: true, lineStyle: { color: ERRO, width: 1.5 }, connectNulls: false })),
    ],
  };
}

export interface ItemIntervalo {
  rotulo: string;
  estimativa: number;
  inferior: number;
  superior: number;
  detalhe?: string;
  regiao?: Regiao | null;
}

/** Estimativas com intervalo, ordenadas (gráfico de "lagarta" dos efeitos de grupo). */
export function opcaoIntervalos(itens: ItemIntervalo[], nomeValor: string, porRegiao = false): EChartsCoreOption {
  const ordenados = [...itens].sort((a, b) => a.estimativa - b.estimativa);
  return {
    animation: false,
    grid: { left: 64, right: 24, top: porRegiao ? 32 : 12, bottom: 40 },
    legend: porRegiao ? { ...legendaPadrao(), data: REGIOES.filter(r => itens.some(i => i.regiao === r)).map(r => ({ name: r, icon: SIMBOLO_REGIAO[r], itemStyle: { color: COR_REGIAO[r] } })) } : undefined,
    tooltip: {
      trigger: 'item',
      ...tooltipBase(),
      formatter: (p: { seriesType: string; dataIndex: number }) => {
        if (p.seriesType !== 'scatter') return '';
        const i = ordenados[p.dataIndex];
        return `${tituloTooltipHtml(i.rotulo)}${fmt(i.estimativa, 3)} [${fmt(i.inferior, 3)}; ${fmt(i.superior, 3)}]${i.detalhe ? `<br/>${escaparHtml(i.detalhe)}` : ''}`;
      },
    },
    xAxis: eixoValor(nomeValor, { nameGap: 26 }),
    yAxis: { type: 'category', data: ordenados.map(i => i.rotulo), axisLabel: { fontSize: 10, interval: 0 }, axisTick: { show: false } },
    series: [
      {
        type: 'line',
        data: ordenados.flatMap((i, k) => [[i.inferior, k], [i.superior, k], '-']),
        showSymbol: false,
        silent: true,
        lineStyle: { color: NEUTRO, width: 1.5 },
        markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: ERRO, type: 'solid' }, data: [{ xAxis: 0 }] },
      },
      {
        type: 'scatter',
        // Com cores por região, cada ponto leva a cor e a forma da sua região
        data: ordenados.map((i, k) => ({
          value: [i.estimativa, k],
          ...(porRegiao && i.regiao ? { symbol: SIMBOLO_REGIAO[i.regiao], itemStyle: { color: COR_REGIAO[i.regiao] } } : {}),
        })),
        symbolSize: 9,
        itemStyle: { color: SERIES[0] },
      },
      // Séries vazias só para a legenda das regiões
      ...(porRegiao ? REGIOES.map(r => ({ type: 'scatter', name: r, data: [], itemStyle: { color: COR_REGIAO[r] }, symbol: SIMBOLO_REGIAO[r] })) : []),
    ],
  };
}
