import { useMemo } from 'react';
import { Grid3x3, Layers, ShieldAlert } from 'lucide-react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../core/api/client';
import { Grafico } from '../../../../shared/charts/Grafico';
import { COR, DIVERGENTE, SERIES, eixoCategoria, eixoValor, escaparHtml, tooltipEscuro } from '../../../../shared/charts/temaEcharts';
import { PainelGrafico } from '../../../../shared/components/cards/PainelGrafico';
import { MensagemErro } from '../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../shared/components/estados/OverlayCarregando';
import { Bloco, TabelaSimples } from '../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro, fmtPct } from '../../../../shared/utils/formatadores';
import { useAjustes, useDetalheAjuste, useDiagnosticoAjuste } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';
import { nomeFator } from '../../schemas/comum.schema';
import type { CargaAjuste } from '../../schemas/meta.schema';

const LIMITE_VIF = 10;

function opcaoCorrelacao(rotulos: string[], matriz: number[][], comValores: boolean): EChartsCoreOption {
  const dados = matriz.flatMap((linha, i) => linha.map((r, j) => [j, i, r]));
  return {
    animation: false,
    grid: { left: comValores ? 150 : 190, right: 70, top: 12, bottom: comValores ? 70 : 150 },
    tooltip: {
      ...tooltipEscuro(),
      formatter: (p: { data: [number, number, number] }) =>
        `${escaparHtml(rotulos[p.data[1]])}<br/>× ${escaparHtml(rotulos[p.data[0]])}<br/>r = <b>${fmt(p.data[2], 3)}</b>`,
    },
    xAxis: eixoCategoria(rotulos, { axisLabel: { color: COR.tintaSecundaria, fontSize: 10, rotate: 40, interval: 0 }, splitArea: { show: false } }),
    yAxis: eixoCategoria(rotulos, { axisLabel: { color: COR.tintaSecundaria, fontSize: 10, interval: 0 }, inverse: true }),
    visualMap: {
      min: -1,
      max: 1,
      calculable: false,
      orient: 'vertical',
      right: 4,
      top: 'middle',
      itemHeight: 140,
      text: ['+1', '−1'],
      textStyle: { color: COR.tintaSecundaria, fontSize: 10 },
      inRange: { color: [...DIVERGENTE] },
    },
    series: [
      {
        type: 'heatmap',
        data: dados,
        label: { show: comValores, color: COR.tintaPrimaria, fontSize: 11, formatter: (p: { data: number[] }) => fmt(p.data[2], 2) },
        itemStyle: { borderColor: '#020617', borderWidth: 2 },
      },
    ],
  };
}

export function AbaPCA({ contexto }: { contexto: ContextoPainel }) {
  const ajustes = useAjustes();
  const detalhe = useDetalheAjuste(contexto.ajuste);
  const diagnostico = useDiagnosticoAjuste(contexto.ajuste);
  const ajusteInfo = detalhe.data?.ajuste;
  const ehLegado = ajusteInfo?.origem === 'legado';

  const opcaoVariancia = useMemo<EChartsCoreOption | null>(() => {
    const fatores = detalhe.data?.fatores ?? [];
    if (!fatores.length) return null;
    return {
      animation: false,
      grid: { left: 170, right: 56, top: 8, bottom: 32 },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, ...tooltipEscuro(), valueFormatter: (v: number) => fmtPct(v) },
      xAxis: eixoValor('Variância explicada pelo 1º componente do tema', { min: 0, max: 1, scale: false, nameGap: 24, axisLabel: { color: COR.tintaSecundaria, formatter: (v: number) => fmtPct(v, 0) } }),
      yAxis: eixoCategoria(fatores.map(f => f.nome_fator), { inverse: true }),
      series: [
        {
          type: 'bar',
          data: fatores.map(f => f.variancia_explicada),
          barWidth: '55%',
          itemStyle: { color: SERIES[0], borderRadius: [0, 4, 4, 0] },
          label: { show: true, position: 'right', color: COR.tintaPrimaria, fontSize: 11, formatter: (p: { value: number }) => fmtPct(p.value) },
        },
      ],
    };
  }, [detalhe.data]);

  const opcaoVif = useMemo<EChartsCoreOption | null>(() => {
    const vif = diagnostico.data?.vif_bruto;
    if (!vif?.length) return null;
    const ordenado = [...vif].sort((a, b) => (b.vif ?? Infinity) - (a.vif ?? Infinity));
    return {
      animation: false,
      grid: { left: 200, right: 40, top: 8, bottom: 40 },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, ...tooltipEscuro(), valueFormatter: (v: number) => fmt(v, 1) },
      xAxis: eixoValor('VIF usual (com intercepto), escala log', { type: 'log', min: 1, scale: false, nameGap: 26 }),
      yAxis: eixoCategoria(ordenado.map(v => v.variavel), { inverse: true, axisLabel: { color: COR.tintaSecundaria, fontSize: 10, interval: 0 } }),
      series: [
        {
          type: 'bar',
          data: ordenado.map(v => v.vif ?? null),
          barWidth: '60%',
          itemStyle: { color: SERIES[1], borderRadius: [0, 4, 4, 0] },
          markLine: {
            silent: true,
            symbol: 'none',
            lineStyle: { color: COR.neutro, type: 'solid', width: 1.5 },
            label: { color: COR.tintaSecundaria, formatter: `VIF = ${LIMITE_VIF}`, position: 'insideEndTop' },
            data: [{ xAxis: LIMITE_VIF }],
          },
        },
      ],
    };
  }, [diagnostico.data]);

  const opcaoCorrFatores = useMemo(
    () => (diagnostico.data ? opcaoCorrelacao(diagnostico.data.fatores.map(nomeFator), diagnostico.data.correlacao_fatores, true) : null),
    [diagnostico.data],
  );
  const opcaoCorrBruta = useMemo(
    () => (diagnostico.data ? opcaoCorrelacao(diagnostico.data.variaveis, diagnostico.data.correlacao_bruta, false) : null),
    [diagnostico.data],
  );

  const erro = detalhe.isError ? detalhe.error : diagnostico.isError ? diagnostico.error : ajustes.isError ? ajustes.error : null;
  const cargasPorFator = (detalhe.data?.cargas ?? []).reduce<Record<string, CargaAjuste[]>>((acc, c) => {
    (acc[c.cod_fator] ??= []).push(c);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      {erro && <MensagemErro texto={mensagemErroApi(erro, 'Falha ao carregar o ajuste da PCA.')} />}

      <Bloco titulo={ajusteInfo ? `Ajuste ${ajusteInfo.cod_ajuste}` : 'Ajuste da PCA'}>
        {ajusteInfo ? (
          <div className="text-sm text-slate-300 space-y-1">
            <p>{ajusteInfo.descricao}</p>
            <p className="text-xs text-slate-400">
              Dados de {ajusteInfo.ano_dados} · origem {ajusteInfo.origem} · especificação {ajusteInfo.especificacao} · {fmtInteiro(ajusteInfo.n_amostra)} municípios
              (população ≥ {fmtInteiro(ajusteInfo.pop_minima)}){ajusteInfo.versao_sklearn ? ` · scikit-learn ${ajusteInfo.versao_sklearn}` : ''}.
              Cada tema é padronizado e resumido pelo seu primeiro componente; o sinal é fixado por uma variável âncora.
            </p>
          </div>
        ) : (
          <p className="text-sm text-slate-500">Carregando…</p>
        )}
      </Bloco>

      {ehLegado && (
        <p className="text-sm text-amber-200 bg-amber-950/30 border border-amber-900/60 rounded-lg px-4 py-3">
          O ajuste legado guarda só os escores do estudo original, sem as cargas. O ajuste recalculado (pca_{ajusteInfo?.ano_dados}) os
          reproduz com diferença menor que 2 × 10⁻⁴ e traz a variância e as cargas: escolha-o no seletor “Ajuste da PCA”.
        </p>
      )}

      {!ehLegado && (
        <div className="grid gap-6 lg:grid-cols-2">
          <PainelGrafico
            Icone={Layers}
            classeIcone="text-purple-400"
            titulo="Variância explicada por tema"
            altura="300px"
            sobreposicao={detalhe.isFetching && <OverlayCarregandoPainel classeSpinner="text-purple-400" />}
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
          </PainelGrafico>

          <Bloco titulo="Cargas fatoriais por tema">
            <div className="space-y-4 max-h-[300px] overflow-auto pr-1">
              {Object.entries(cargasPorFator).map(([fator, cargas]) => (
                <div key={fator}>
                  <p className="text-xs font-bold text-purple-300 mb-1">{nomeFator(fator)}</p>
                  <TabelaSimples
                    cabecalho={['Indicador', 'Carga', 'Coeficiente']}
                    linhas={cargas.map(c => [c.nome_indicador, fmt(c.carga_fatorial, 3), fmt(c.coeficiente, 3)])}
                  />
                </div>
              ))}
            </div>
          </Bloco>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <PainelGrafico
          Icone={ShieldAlert}
          classeIcone="text-purple-400"
          titulo="Multicolinearidade antes da PCA"
          subtitulo={diagnostico.data && `${diagnostico.data.variaveis.length} indicadores, ${fmtInteiro(diagnostico.data.n)} municípios. O estudo original (Tabela 4) usou o VIF sem intercepto, que infla os valores.`}
          altura="480px"
          sobreposicao={diagnostico.isFetching && <OverlayCarregandoPainel classeSpinner="text-purple-400" />}
          tabela={
            diagnostico.data && (
              <TabelaSimples
                cabecalho={['Indicador', 'VIF usual', 'VIF sem intercepto (TCC)']}
                linhas={diagnostico.data.vif_bruto.map(v => [v.variavel, v.vif === null ? '∞' : fmt(v.vif, 2), v.vif_sem_constante === null ? '∞' : fmt(v.vif_sem_constante, 2)])}
              />
            )
          }
        >
          {opcaoVif && <Grafico opcao={opcaoVif} rotulo="VIF de cada indicador antes da PCA" />}
        </PainelGrafico>

        <div className="space-y-6">
          <PainelGrafico
            Icone={Grid3x3}
            classeIcone="text-purple-400"
            titulo="Correlação entre os fatores"
            subtitulo="Azul: positiva; vermelho: negativa."
            altura="360px"
            sobreposicao={diagnostico.isFetching && <OverlayCarregandoPainel classeSpinner="text-purple-400" />}
            tabela={
              diagnostico.data && (
                <TabelaSimples
                  cabecalho={['Fator', ...diagnostico.data.fatores.map(nomeFator), 'VIF']}
                  linhas={diagnostico.data.fatores.map((f, i) => [
                    nomeFator(f),
                    ...diagnostico.data.correlacao_fatores[i].map(r => fmt(r, 3)),
                    fmt(diagnostico.data.vif_fatores.find(v => v.fator === f)?.vif ?? null, 2),
                  ])}
                />
              )
            }
          >
            {opcaoCorrFatores && <Grafico opcao={opcaoCorrFatores} rotulo="Matriz de correlação entre os cinco fatores" />}
          </PainelGrafico>
          {diagnostico.data && (
            <TabelaSimples
              cabecalho={['Fator', 'VIF depois da PCA']}
              linhas={diagnostico.data.vif_fatores.map(v => [nomeFator(v.fator), fmt(v.vif, 2)])}
              rodape={`VIF máximo depois da PCA: ${fmt(Math.max(...diagnostico.data.vif_fatores.map(v => v.vif ?? Infinity)), 2)}.`}
            />
          )}
        </div>
      </div>

      <PainelGrafico
        Icone={Grid3x3}
        classeIcone="text-purple-400"
        titulo="Correlação entre os indicadores brutos"
        subtitulo="Passe o mouse para ler o valor; a tabela traz a matriz completa."
        altura="480px"
        tabela={
          diagnostico.data && (
            <TabelaSimples
              cabecalho={['', ...diagnostico.data.variaveis]}
              linhas={diagnostico.data.variaveis.map((v, i) => [v, ...diagnostico.data.correlacao_bruta[i].map(r => fmt(r, 2))])}
            />
          )
        }
      >
        {opcaoCorrBruta && <Grafico opcao={opcaoCorrBruta} rotulo="Matriz de correlação entre os indicadores antes da PCA" />}
      </PainelGrafico>
    </div>
  );
}
