import { useMemo } from 'react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../core/api/client';
import { Grafico } from '../../../../shared/charts/Grafico';
import { CROMO, DIVERGENTE, NEUTRO, SERIES, eixoCategoria, eixoValor, escaparHtml, tooltipBase, type Cromo } from '../../../../shared/charts/temaEcharts';
import { Aviso, MensagemErro } from '../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../shared/components/estados/OverlayCarregando';
import { Bloco, TabelaSimples } from '../../../../shared/components/estatistica/Tabelas';
import { Ajuda } from '../../../../shared/components/ui/Ajuda';
import { GradeKpi } from '../../../../shared/components/ui/Kpi';
import { Painel } from '../../../../shared/components/ui/Painel';
import { useTema } from '../../../../shared/tema/tema';
import { fmt, fmtInteiro, fmtPct } from '../../../../shared/utils/formatadores';
import { useDetalheAjuste, useDiagnosticoAjuste } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';
import { nomeFator } from '../../schemas/comum.schema';
import type { CargaAjuste } from '../../schemas/meta.schema';

const LIMITE_VIF = 10;

function opcaoCorrelacao(rotulos: string[], matriz: number[][], comValores: boolean, cromo: Cromo): EChartsCoreOption {
  const dados = matriz.flatMap((linha, i) => linha.map((r, j) => [j, i, r]));
  return {
    animation: false,
    grid: { left: comValores ? 150 : 190, right: 70, top: 12, bottom: comValores ? 70 : 150 },
    tooltip: {
      ...tooltipBase(),
      formatter: (p: { data: [number, number, number] }) => `${escaparHtml(rotulos[p.data[1]])}<br/>× ${escaparHtml(rotulos[p.data[0]])}<br/>r = <b>${fmt(p.data[2], 3)}</b>`,
    },
    xAxis: eixoCategoria(rotulos, { axisLabel: { fontSize: 10, rotate: 40, interval: 0 } }),
    yAxis: eixoCategoria(rotulos, { axisLabel: { fontSize: 10, interval: 0 }, inverse: true }),
    visualMap: { min: -1, max: 1, calculable: false, orient: 'vertical', right: 4, top: 'middle', itemHeight: 140, text: ['+1', '−1'], textStyle: { fontSize: 10 }, inRange: { color: [...DIVERGENTE] } },
    series: [
      {
        type: 'heatmap',
        data: dados,
        // Texto escuro sem contorno: as cores da escala divergente têm luminosidade média nos dois
        // temas, e o contraste do texto escuro com elas fica acima de 5:1
        label: { show: comValores, color: '#0f172a', textBorderWidth: 0, fontSize: 11, formatter: (p: { data: number[] }) => fmt(p.data[2], 2) },
        itemStyle: { borderColor: cromo.superficie, borderWidth: 2 },
      },
    ],
  };
}

export function AbaPCA({ contexto }: { contexto: ContextoPainel }) {
  const tema = useTema(e => e.tema);
  const cromo = CROMO[tema];
  const detalhe = useDetalheAjuste(contexto.ajuste);
  const diagnostico = useDiagnosticoAjuste(contexto.ajuste);
  const ajusteInfo = detalhe.data?.ajuste;
  const ehLegado = ajusteInfo?.origem === 'legado';

  const opcaoVariancia = useMemo<EChartsCoreOption | null>(() => {
    const fatores = detalhe.data?.fatores ?? [];
    if (!fatores.length) return null;
    return {
      animation: false,
      grid: { left: 170, right: 60, top: 8, bottom: 32 },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, ...tooltipBase(), valueFormatter: (v: number) => fmtPct(v) },
      xAxis: eixoValor('Variância explicada pelo 1º componente do tema', { min: 0, max: 1, scale: false, nameGap: 24, axisLabel: { formatter: (v: number) => fmtPct(v, 0) } }),
      yAxis: eixoCategoria(fatores.map(f => f.nome_fator), { inverse: true }),
      series: [
        {
          type: 'bar',
          data: fatores.map(f => f.variancia_explicada),
          barWidth: '55%',
          itemStyle: { color: SERIES[0], borderRadius: [0, 4, 4, 0] },
          label: { show: true, position: 'right', fontSize: 11, color: cromo.texto2, textBorderWidth: 0, formatter: (p: { value: number }) => fmtPct(p.value) },
        },
      ],
    };
  }, [detalhe.data, cromo]);

  const opcaoVif = useMemo<EChartsCoreOption | null>(() => {
    const vif = diagnostico.data?.dados.vif_bruto;
    if (!vif?.length) return null;
    const ordenado = [...vif].sort((a, b) => (b.vif ?? Infinity) - (a.vif ?? Infinity));
    return {
      animation: false,
      grid: { left: 200, right: 40, top: 8, bottom: 40 },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, ...tooltipBase(), valueFormatter: (v: number) => fmt(v, 1) },
      xAxis: eixoValor('VIF usual (com intercepto), escala log', { type: 'log', min: 1, scale: false, nameGap: 26 }),
      yAxis: eixoCategoria(ordenado.map(v => v.variavel), { inverse: true, axisLabel: { fontSize: 10, interval: 0 } }),
      series: [
        {
          type: 'bar',
          data: ordenado.map(v => v.vif ?? null),
          barWidth: '60%',
          itemStyle: { color: SERIES[1], borderRadius: [0, 4, 4, 0] },
          markLine: { silent: true, symbol: 'none', lineStyle: { color: NEUTRO, type: 'solid', width: 1.5 }, label: { formatter: `VIF = ${LIMITE_VIF}`, position: 'insideEndTop' }, data: [{ xAxis: LIMITE_VIF }] },
        },
      ],
    };
  }, [diagnostico.data]);

  const diag = diagnostico.data?.dados;
  const opcaoCorrFatores = useMemo(() => (diag ? opcaoCorrelacao(diag.fatores.map(nomeFator), diag.correlacao_fatores, true, cromo) : null), [diag, cromo]);
  const opcaoCorrBruta = useMemo(() => (diag ? opcaoCorrelacao(diag.variaveis, diag.correlacao_bruta, false, cromo) : null), [diag, cromo]);

  const erro = detalhe.isError ? detalhe.error : diagnostico.isError ? diagnostico.error : null;
  const cargasPorFator = (detalhe.data?.cargas ?? []).reduce<Record<string, CargaAjuste[]>>((acc, c) => {
    (acc[c.cod_fator] ??= []).push(c);
    return acc;
  }, {});
  const vifMaxFatores = diag ? Math.max(...diag.vif_fatores.map(v => v.vif ?? Infinity)) : null;
  const acimaDe10 = diag ? diag.vif_bruto.filter(v => (v.vif ?? Infinity) > LIMITE_VIF).length : null;
  const overlay = (ativo: boolean) => (ativo ? <OverlayCarregandoPainel /> : undefined);

  return (
    <div className="space-y-5">
      {erro && <MensagemErro texto={mensagemErroApi(erro, 'Falha ao carregar o ajuste da PCA.')} />}

      <GradeKpi
        colunas="lg:grid-cols-4"
        itens={[
          { rotulo: 'Ajuste', valor: ajusteInfo?.cod_ajuste ?? '-', nota: ajusteInfo ? `${ajusteInfo.origem} · especificação ${ajusteInfo.especificacao}` : undefined },
          { rotulo: 'Municípios', valor: ajusteInfo ? fmtInteiro(ajusteInfo.n_amostra) : '-', nota: ajusteInfo ? `${ajusteInfo.ano_dados}, ≥ ${fmtInteiro(ajusteInfo.pop_minima)} hab.` : undefined },
          { rotulo: 'Indicadores com VIF > 10', valor: acimaDe10 !== null ? `${acimaDe10} de ${diag?.vif_bruto.length}` : '-', nota: 'antes da PCA', ajuda: 'vif' },
          { rotulo: 'VIF máximo dos fatores', valor: fmt(vifMaxFatores, 2), nota: 'depois da PCA', ajuda: 'vif' },
        ]}
      />

      {ehLegado && (
        <Aviso>
          O ajuste legado guarda só os escores do estudo original, sem as cargas. O ajuste recalculado (pca_{ajusteInfo?.ano_dados}) os reproduz com
          diferença menor que 2 × 10⁻⁴ e traz a variância e as cargas: escolha-o em “Ajuste da PCA”, na barra superior.
        </Aviso>
      )}

      {!ehLegado && (
        <div className="grid gap-5 xl:grid-cols-2">
          <Painel
            titulo="Variância explicada por tema"
            ajuda="variancia_explicada"
            subtitulo="Cada tema é padronizado e resumido pelo primeiro componente; o sinal é fixado por uma variável âncora."
            altura="h-[320px]"
            sobreposicao={overlay(detalhe.isFetching)}
            tabela={
              detalhe.data && (
                <TabelaSimples
                  cabecalho={['Fator', 'Autovalor', 'Variância explicada', 'Sinal invertido']}
                  linhas={detalhe.data.fatores.map(f => [f.nome_fator, fmt(f.autovalor, 3), fmtPct(f.variancia_explicada), f.sinal_invertido ? 'sim' : 'não'])}
                />
              )
            }
          >
            {opcaoVariancia && <Grafico opcao={opcaoVariancia} rotulo="Variância explicada pelo primeiro componente de cada tema" />}
          </Painel>

          <Bloco titulo="Cargas fatoriais por tema">
            <div className="grid gap-4 sm:grid-cols-2 max-h-[320px] overflow-auto pr-1">
              {Object.entries(cargasPorFator).map(([fator, cargas]) => (
                <div key={fator}>
                  <p className="text-xs font-semibold text-acento mb-1">{nomeFator(fator)}</p>
                  <TabelaSimples cabecalho={['Indicador', 'Carga', 'Coef.']} linhas={cargas.map(c => [c.nome_indicador, fmt(c.carga_fatorial, 3), fmt(c.coeficiente, 3)])} />
                </div>
              ))}
            </div>
          </Bloco>
        </div>
      )}

      <div className="grid gap-5 xl:grid-cols-2">
        <Painel
          titulo="Multicolinearidade antes da PCA"
          ajuda="vif"
          subtitulo={diag && `${diag.variaveis.length} indicadores, ${fmtInteiro(diag.n)} municípios. O estudo original (Tabela 4) usou o VIF sem intercepto, que infla os valores.`}
          altura="h-[520px]"
          sobreposicao={overlay(diagnostico.isFetching)}
          tabela={
            diag && (
              <TabelaSimples
                cabecalho={['Indicador', 'VIF usual', 'VIF sem intercepto (TCC)']}
                linhas={diag.vif_bruto.map(v => [v.variavel, v.vif === null ? '∞' : fmt(v.vif, 2), v.vif_sem_constante === null ? '∞' : fmt(v.vif_sem_constante, 2)])}
              />
            )
          }
        >
          {opcaoVif && <Grafico opcao={opcaoVif} rotulo="VIF de cada indicador antes da PCA" />}
        </Painel>

        <Painel
          titulo="Correlação entre os fatores"
          subtitulo="Azul: positiva; vermelho: negativa."
          altura="h-[520px]"
          sobreposicao={overlay(diagnostico.isFetching)}
          tabela={
            diag && (
              <TabelaSimples
                cabecalho={['Fator', ...diag.fatores.map(nomeFator), 'VIF']}
                linhas={diag.fatores.map((f, i) => [nomeFator(f), ...diag.correlacao_fatores[i].map(r => fmt(r, 3)), fmt(diag.vif_fatores.find(v => v.fator === f)?.vif ?? null, 2)])}
              />
            )
          }
        >
          {opcaoCorrFatores && <Grafico opcao={opcaoCorrFatores} rotulo="Matriz de correlação entre os cinco fatores" />}
        </Painel>
      </div>

      <Painel
        titulo={<>Correlação entre os indicadores brutos <Ajuda chave="pearson" /></>}
        subtitulo="Passe o mouse para ler o valor; a tabela traz a matriz completa."
        altura="h-[520px]"
        tabela={diag && <TabelaSimples cabecalho={['', ...diag.variaveis]} linhas={diag.variaveis.map((v, i) => [v, ...diag.correlacao_bruta[i].map(r => fmt(r, 2))])} />}
      >
        {opcaoCorrBruta && <Grafico opcao={opcaoCorrBruta} rotulo="Matriz de correlação entre os indicadores antes da PCA" />}
      </Painel>
    </div>
  );
}
