import ReactEChartsCore from 'echarts-for-react/lib/core';
import * as echarts from 'echarts/core';
import { BarChart, BoxplotChart, HeatmapChart, LineChart, MapChart, ScatterChart } from 'echarts/charts';
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
  VisualMapComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import type { EChartsCoreOption } from 'echarts/core';

// Só os módulos usados pelo painel (o pacote completo do ECharts tem ~1 MB)
echarts.use([
  BarChart,
  BoxplotChart,
  HeatmapChart,
  LineChart,
  MapChart,
  ScatterChart,
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
  VisualMapComponent,
  CanvasRenderer,
]);

interface GraficoProps {
  opcao: EChartsCoreOption;
  /** Descrição curta para leitores de tela (o canvas não é lido). */
  rotulo: string;
}

// Ocupa o painel inteiro; `notMerge` evita restos de séries de um filtro anterior
export function Grafico({ opcao, rotulo }: GraficoProps) {
  return (
    <div role="img" aria-label={rotulo} className="w-full h-full">
      <ReactEChartsCore echarts={echarts} option={opcao} notMerge style={{ height: '100%', width: '100%' }} />
    </div>
  );
}
