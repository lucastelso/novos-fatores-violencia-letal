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
import { useTema } from '../tema/tema';
import { CROMO, temaECharts } from './temaEcharts';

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
echarts.registerTheme('painel-claro', temaECharts(CROMO.claro));
echarts.registerTheme('painel-escuro', temaECharts(CROMO.escuro));

interface GraficoProps {
  opcao: EChartsCoreOption;
  /** Descrição curta para leitores de tela (o canvas não é lido). */
  rotulo: string;
}

// Ocupa o contêiner inteiro; `notMerge` evita restos de séries de um filtro anterior. A troca
// de tema recria o gráfico com o tema registrado correspondente.
export function Grafico({ opcao, rotulo }: GraficoProps) {
  const tema = useTema(e => e.tema);
  return (
    <div role="img" aria-label={rotulo} className="w-full h-full">
      <ReactEChartsCore
        key={tema}
        echarts={echarts}
        option={opcao}
        theme={tema === 'escuro' ? 'painel-escuro' : 'painel-claro'}
        notMerge
        style={{ height: '100%', width: '100%' }}
      />
    </div>
  );
}
