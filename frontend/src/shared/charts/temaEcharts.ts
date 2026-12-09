// Cores e peças de tema repetidas nos options do ECharts.
//
// - Cores de DADOS (séries, rampas): as mesmas nos dois temas. A paleta categórica é a de
//   referência da skill de visualização (passos do modo escuro), validada sobre os fundos
//   claro e escuro usados aqui (CVD, contraste; o amarelo fica abaixo de 3:1 no claro, e o
//   alívio é a visão em tabela e o símbolo por região). As cores seguem a entidade, em ordem
//   fixa; em scatter com cor por categoria, a forma do marcador é a codificação secundária.
// - Cores de CROMO (texto, eixos, grade, tooltip, fundo sem dado): por tema, nos temas
//   registrados em Grafico.tsx; os construtores não as fixam.
import type { DefaultLabelFormatterCallbackParams } from 'echarts';
import type { Tema } from '../tema/tema';

/** Ordem fixa das séries categóricas (nunca ciclar: acima de 5, agrupar ou facetar). */
export const SERIES = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b'] as const;

/** Divergente azul ↔ vermelho com cinza no meio (correlações de −1 a 1). */
export const DIVERGENTE = ['#eb6263', '#c98a8b', '#b4b4b4', '#7aa6d6', '#338ced'] as const;

/** Linha de referência (identidade, zero, limites): neutra nos dois temas. */
export const NEUTRO = '#94a3b8';

export interface Cromo {
  texto: string;
  texto2: string;
  eixo: string;
  grade: string;
  superficie: string;
  tooltipFundo: string;
  tooltipBorda: string;
  tooltipTexto: string;
  semDado: string;
  destaque: string;
}

export const CROMO: Record<Tema, Cromo> = {
  claro: {
    texto: '#0f172a', texto2: '#475569', eixo: '#94a3b8', grade: '#e2e8f0', superficie: '#ffffff',
    tooltipFundo: '#ffffff', tooltipBorda: '#cbd5e1', tooltipTexto: '#0f172a', semDado: '#e2e8f0', destaque: '#0f172a',
  },
  escuro: {
    texto: '#efefef', texto2: '#9c9c9c', eixo: '#474747', grade: '#303030', superficie: '#020617',
    tooltipFundo: '#1e293b', tooltipBorda: '#334155', tooltipTexto: '#f8fafc', semDado: '#1e293b', destaque: '#f1f5f9',
  },
};

/** Tema do ECharts (registrado em Grafico.tsx) com o cromo de um tema do painel. */
export function temaECharts(c: Cromo): object {
  const eixo = {
    axisLine: { lineStyle: { color: c.eixo } },
    axisTick: { lineStyle: { color: c.eixo } },
    axisLabel: { color: c.texto2 },
    splitLine: { lineStyle: { color: c.grade, type: 'solid' } },
    nameTextStyle: { color: c.texto2 },
  };
  return {
    backgroundColor: 'transparent',
    color: [...SERIES],
    textStyle: { color: c.texto2 },
    legend: { textStyle: { color: c.texto2 } },
    tooltip: { backgroundColor: c.tooltipFundo, borderColor: c.tooltipBorda, textStyle: { color: c.tooltipTexto } },
    categoryAxis: eixo,
    valueAxis: eixo,
    logAxis: eixo,
    visualMap: { textStyle: { color: c.texto2 } },
    scatter: { itemStyle: { borderColor: c.superficie, borderWidth: 1 } },
    map: {
      itemStyle: { areaColor: c.semDado, borderColor: c.superficie, borderWidth: 0.2 },
      emphasis: { itemStyle: { areaColor: c.destaque }, label: { show: false } },
      label: { show: false },
    },
  };
}

export const tooltipBase = () => ({ textStyle: { fontSize: 12 }, confine: true });

const textoEixo = () => ({ fontSize: 11 });

// Rótulos numéricos dos eixos em pt-BR (vírgula decimal, ponto de milhar)
const NUMERO_EIXO = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
export const formatarEixo = (v: number) => NUMERO_EIXO.format(v);

export const eixoValor = (nome?: string, extra: Record<string, unknown> = {}) => ({
  type: 'value' as const,
  name: nome,
  nameLocation: 'middle' as const,
  nameGap: 36,
  nameTextStyle: textoEixo(),
  axisLabel: { ...textoEixo(), formatter: formatarEixo },
  axisLine: { show: true },
  splitLine: { show: true },
  scale: true,
  ...extra,
});

export const eixoCategoria = (dados: string[], extra: Record<string, unknown> = {}) => ({
  type: 'category' as const,
  data: dados,
  axisLabel: textoEixo(),
  axisTick: { show: false },
  ...extra,
});

export const legendaPadrao = () => ({ top: 0, textStyle: { fontSize: 11 }, itemWidth: 14, itemHeight: 8 });

// Tooltips com formatter em função são HTML: todo texto vindo do banco passa por aqui antes de ser interpolado
const ENTIDADES_HTML: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const escaparHtml = (valor: string | number | null | undefined) =>
  String(valor ?? '').replace(/[&<>"']/g, (c) => ENTIDADES_HTML[c]);

export const tituloTooltipHtml = (texto: string | number) =>
  `<div style="font-weight:bold; border-bottom:1px solid ${NEUTRO}; padding-bottom:4px; margin-bottom:4px;">${escaparHtml(texto)}</div>`;

// Parâmetro dos callbacks do ECharts (formatter, itemStyle.color, eventos) com `data` e `value`
// tipados pelo que o gráfico realmente recebe. Tooltips com trigger 'axis' recebem um array dele.
export type ParametroEcharts<TDado, TValor = number> =
  Omit<DefaultLabelFormatterCallbackParams, 'data' | 'value'> & { data: TDado; value: TValor };
