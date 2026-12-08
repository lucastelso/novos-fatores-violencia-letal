// Papéis de cor e peças de tema repetidas nos options do ECharts (tema escuro).
// Paleta categórica: a referência validada da skill de visualização (modo escuro), checada
// contra os fundos slate-900 e slate-950 (CVD, contraste, faixa de luminosidade). As
// cores seguem a entidade, em ordem fixa; em scatter com cor por categoria, no máximo 3.
// São fábricas (retornam objetos novos) para nunca compartilhar referência mutável entre gráficos.
import type { DefaultLabelFormatterCallbackParams } from 'echarts';

export const COR = {
  tintaPrimaria: '#efefef',
  tintaSecundaria: '#9c9c9c',
  grade: '#303030',
  eixo: '#474747',
  fundoTooltip: '#1e293b',
  neutro: '#94a3b8', // marcas sem identidade de série (ex.: reta de referência)
} as const;

/** Ordem fixa das séries categóricas (nunca ciclar: acima de 5, agrupar ou facetar). */
export const SERIES = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b'] as const;

/** Divergente azul ↔ vermelho com cinza no meio (correlações de −1 a 1). */
export const DIVERGENTE = ['#eb6263', '#8f4a4b', '#383838', '#2a5f9e', '#338ced'] as const;

/** Sequencial de um tom (azul), do fundo para o mais intenso. */
export const SEQUENCIAL = ['#0e3d7e', '#1b64be', '#338ced', '#6aabf1', '#b6d5f8'] as const;

export const tooltipEscuro = () => ({
  backgroundColor: COR.fundoTooltip,
  borderColor: '#334155',
  textStyle: { color: '#f8fafc', fontSize: 12 },
});

/** Grade sólida e discreta (gridline tracejada é ruído). */
export const linhaGrade = () => ({ lineStyle: { color: COR.grade, type: 'solid' as const, width: 1 } });

const textoEixo = () => ({ color: COR.tintaSecundaria, fontSize: 11 });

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
  axisLine: { show: true, lineStyle: { color: COR.eixo } },
  splitLine: linhaGrade(),
  scale: true,
  ...extra,
});

export const eixoCategoria = (dados: string[], extra: Record<string, unknown> = {}) => ({
  type: 'category' as const,
  data: dados,
  axisLabel: textoEixo(),
  axisLine: { lineStyle: { color: COR.eixo } },
  axisTick: { show: false },
  ...extra,
});

export const legendaPadrao = () => ({ top: 0, textStyle: { color: COR.tintaSecundaria, fontSize: 11 }, itemWidth: 14, itemHeight: 8 });

// Tooltips com formatter em função são HTML: todo texto vindo do banco passa por aqui antes de ser interpolado
const ENTIDADES_HTML: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const escaparHtml = (valor: string | number | null | undefined) =>
  String(valor ?? '').replace(/[&<>"']/g, (c) => ENTIDADES_HTML[c]);

export const tituloTooltipHtml = (texto: string | number) =>
  `<div style="font-weight:bold; border-bottom:1px solid #334155; padding-bottom:4px; margin-bottom:4px;">${escaparHtml(texto)}</div>`;

// Parâmetro dos callbacks do ECharts (formatter, itemStyle.color, eventos) com `data` e `value`
// tipados pelo que o gráfico realmente recebe. Tooltips com trigger 'axis' recebem um array dele.
export type ParametroEcharts<TDado, TValor = number> =
  Omit<DefaultLabelFormatterCallbackParams, 'data' | 'value'> & { data: TDado; value: TValor };
