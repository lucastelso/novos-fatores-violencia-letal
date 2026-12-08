// Construtores de options do ECharts reutilizados pelas telas de modelos. Funções puras:
// o componente memoriza o resultado com useMemo.
import type { EChartsCoreOption } from 'echarts/core';
import { COR, SERIES, eixoValor, escaparHtml, tituloTooltipHtml, tooltipEscuro, type ParametroEcharts } from './temaEcharts';
import { fmt } from '../utils/formatadores';

export interface PontoXY {
  x: number;
  y: number;
  rotulo: string;
}

const GRADE = { left: 56, right: 20, top: 24, bottom: 48, containLabel: false };

type DadoPonto = [number, number, string];

const tooltipPonto = (nomeX: string, nomeY: string) => ({
  trigger: 'item' as const,
  ...tooltipEscuro(),
  formatter: (p: ParametroEcharts<DadoPonto>) =>
    `${tituloTooltipHtml(p.data[2])}${escaparHtml(nomeX)}: <b>${fmt(p.data[0], 2)}</b><br/>${escaparHtml(nomeY)}: <b>${fmt(p.data[1], 2)}</b>`,
});

/**
 * y (observado) × ŷ (previsto) com a reta identidade (45°): pontos sobre a reta são
 * previsões perfeitas. Os eixos têm a mesma escala para a reta ficar a 45°.
 */
export function opcaoObservadoPrevisto(pontos: PontoXY[], { nomeX = 'Previsto (ŷ)', nomeY = 'Observado (y)' } = {}): EChartsCoreOption {
  const valores = pontos.flatMap(p => [p.x, p.y]);
  const minimo = Math.min(...valores);
  const maximo = Math.max(...valores);
  // Mesma escala nos dois eixos (a reta fica a 45°), começando em 0 se não houver negativo
  const passo = maximo > 50 ? 20 : maximo > 10 ? 5 : 1;
  const limites = { min: minimo >= 0 ? 0 : Math.floor(minimo / passo) * passo, max: Math.ceil(maximo / passo) * passo };
  return {
    animation: false,
    grid: GRADE,
    tooltip: tooltipPonto(nomeX, nomeY),
    xAxis: eixoValor(nomeX, { ...limites, scale: false, nameGap: 28 }),
    yAxis: eixoValor(nomeY, { ...limites, scale: false, nameGap: 40 }),
    series: [
      {
        type: 'line',
        name: 'Identidade (y = ŷ)',
        data: [[limites.min, limites.min], [limites.max, limites.max]],
        showSymbol: false,
        silent: true,
        lineStyle: { color: COR.neutro, width: 1.5, type: 'solid' },
        z: 1,
      },
      {
        type: 'scatter',
        name: 'Municípios',
        data: pontos.map(p => [p.x, p.y, p.rotulo]),
        symbolSize: 8,
        itemStyle: { color: SERIES[0], opacity: 0.8, borderColor: '#020617', borderWidth: 1 },
        z: 2,
      },
    ],
  };
}

/** Resíduos × ajustados, com a linha do zero (padrões em funil indicam heterocedasticidade). */
export function opcaoResiduos(pontos: PontoXY[], { nomeX = 'Ajustado', nomeY = 'Resíduo' } = {}): EChartsCoreOption {
  return {
    animation: false,
    grid: GRADE,
    tooltip: tooltipPonto(nomeX, nomeY),
    xAxis: eixoValor(nomeX, { nameGap: 28 }),
    yAxis: eixoValor(nomeY, { nameGap: 40 }),
    series: [
      {
        type: 'scatter',
        data: pontos.map(p => [p.x, p.y, p.rotulo]),
        symbolSize: 7,
        itemStyle: { color: SERIES[0], opacity: 0.75, borderColor: '#020617', borderWidth: 1 },
        markLine: {
          silent: true,
          symbol: 'none',
          label: { show: false },
          lineStyle: { color: COR.neutro, type: 'solid', width: 1.5 },
          data: [{ yAxis: 0 }],
        },
      },
    ],
  };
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
    grid: GRADE,
    tooltip: tooltipPonto('Quantil teórico', 'Resíduo'),
    xAxis: eixoValor('Quantil teórico da normal', { nameGap: 28 }),
    yAxis: eixoValor('Resíduo ordenado', { nameGap: 40 }),
    series: [
      {
        type: 'line',
        data: [[tMin, media + dp * tMin], [tMax, media + dp * tMax]],
        showSymbol: false,
        silent: true,
        lineStyle: { color: COR.neutro, width: 1.5 },
      },
      {
        type: 'scatter',
        data: pontos.map(p => [p.teorico, p.observado, '']),
        symbolSize: 6,
        itemStyle: { color: SERIES[0], opacity: 0.8 },
      },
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
    grid: { left: 190, right: 40, top: series.length > 1 ? 32 : 12, bottom: 40 },
    legend: series.length > 1 ? { top: 0, data: series.map(s => s.nome), textStyle: { color: COR.tintaSecundaria, fontSize: 11 }, itemWidth: 14, itemHeight: 8 } : undefined,
    tooltip: {
      trigger: 'item',
      ...tooltipEscuro(),
      formatter: (p: { seriesType: string; seriesName: string; dataIndex: number; value: number }) => {
        if (p.seriesType !== 'bar') return '';
        const serie = series.find(s => s.nome === p.seriesName);
        const erro = serie?.erros[p.dataIndex];
        return `${tituloTooltipHtml(categorias[p.dataIndex])}${escaparHtml(nomeValor)}: <b>${formatar(p.value)}</b>${erro !== null && erro !== undefined ? ` ± ${formatar(erro)}` : ''}`;
      },
    },
    xAxis: eixoValor(nomeValor, { nameGap: 26, ...(limites ? { ...limites, scale: false } : {}) }),
    yAxis: { type: 'category', data: categorias, inverse: true, axisLabel: { color: COR.tintaSecundaria, fontSize: 11, interval: 0 }, axisLine: { lineStyle: { color: COR.eixo } }, axisTick: { show: false } },
    series: [
      ...series.map(s => ({
        type: 'bar',
        name: s.nome,
        data: s.valores,
        barGap: '-100%',
        barWidth: '55%',
        itemStyle: { color: s.cor, borderRadius: [0, 4, 4, 0] },
      })),
      ...series.map(s => ({
        type: 'line',
        name: `${s.nome} (erro)`,
        data: erroDe(s),
        showSymbol: false,
        silent: true,
        lineStyle: { color: COR.tintaPrimaria, width: 1.5 },
        connectNulls: false,
      })),
    ],
  };
}

export interface ItemIntervalo {
  rotulo: string;
  estimativa: number;
  inferior: number;
  superior: number;
  detalhe?: string;
}

/** Estimativas com intervalo, ordenadas (gráfico de "lagarta" dos efeitos de grupo). */
export function opcaoIntervalos(itens: ItemIntervalo[], nomeValor: string): EChartsCoreOption {
  const ordenados = [...itens].sort((a, b) => a.estimativa - b.estimativa);
  const rotulos = ordenados.map(i => i.rotulo);
  return {
    animation: false,
    grid: { left: 56, right: 24, top: 12, bottom: 40 },
    tooltip: {
      trigger: 'item',
      ...tooltipEscuro(),
      formatter: (p: { seriesType: string; dataIndex: number }) => {
        if (p.seriesType !== 'scatter') return '';
        const i = ordenados[p.dataIndex];
        return `${tituloTooltipHtml(i.rotulo)}${fmt(i.estimativa, 3)} [${fmt(i.inferior, 3)}; ${fmt(i.superior, 3)}]${i.detalhe ? `<br/>${escaparHtml(i.detalhe)}` : ''}`;
      },
    },
    xAxis: eixoValor(nomeValor, { nameGap: 26 }),
    yAxis: { type: 'category', data: rotulos, axisLabel: { color: COR.tintaSecundaria, fontSize: 10, interval: 0 }, axisLine: { lineStyle: { color: COR.eixo } }, axisTick: { show: false } },
    series: [
      {
        type: 'line',
        data: ordenados.flatMap((i, k) => [[i.inferior, k], [i.superior, k], '-']),
        showSymbol: false,
        silent: true,
        lineStyle: { color: COR.neutro, width: 1.5 },
        markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: COR.eixo, type: 'solid' }, data: [{ xAxis: 0 }] },
      },
      {
        type: 'scatter',
        data: ordenados.map((i, k) => [i.estimativa, k]),
        symbolSize: 8,
        itemStyle: { color: SERIES[0] },
      },
    ],
  };
}
