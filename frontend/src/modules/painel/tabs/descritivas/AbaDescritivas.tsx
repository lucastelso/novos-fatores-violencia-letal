import { useMemo } from 'react';
import { BarChart3, LineChart, Sigma } from 'lucide-react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../core/api/client';
import { paramEnum, paramTexto, useParametrosUrl, validarContraCarregados } from '../../../../core/hooks/useParametrosUrl';
import { Grafico } from '../../../../shared/charts/Grafico';
import { COR, SERIES, eixoCategoria, eixoValor, legendaPadrao, tituloTooltipHtml, tooltipEscuro } from '../../../../shared/charts/temaEcharts';
import { PainelGrafico } from '../../../../shared/components/cards/PainelGrafico';
import { LinhaControles, MensagemErro, Seletor } from '../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../shared/components/estados/OverlayCarregando';
import { GradeMetricas, TabelaSimples } from '../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro } from '../../../../shared/utils/formatadores';
import { useAgregados, useEstatisticas, useIndicadores, useSerieEstatisticas } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';
import type { EstatisticasIndicador } from '../../schemas/dashboard.schema';

const INDICADOR_PADRAO = 'taxa_mvi';
const POP_MINIMA = 100_000;
const N_CLASSES = 20;

const ESQUEMA = {
  indicador: paramTexto('indicador', { maxComprimento: 50, aparar: false }),
  unidade: paramEnum('unidade', ['regiao', 'uf'], 'regiao'),
};

const NOME_UNIDADE = { uf: 'UF', regiao: 'região' } as const;

function opcaoBoxplot(linhas: EstatisticasIndicador[], nome: string): EChartsCoreOption {
  const validas = linhas.filter(l => l.minimo !== null && l.q1 !== null && l.mediana !== null && l.q3 !== null && l.maximo !== null);
  return {
    animation: false,
    grid: { left: 64, right: 20, top: 16, bottom: 40 },
    tooltip: {
      trigger: 'item',
      ...tooltipEscuro(),
      formatter: (p: { name: string; data: number[] }) => {
        const [, min, q1, med, q3, max] = p.data;
        return `${tituloTooltipHtml(p.name)}máx. ${fmt(max, 2)}<br/>Q3 ${fmt(q3, 2)}<br/><b>mediana ${fmt(med, 2)}</b><br/>Q1 ${fmt(q1, 2)}<br/>mín. ${fmt(min, 2)}`;
      },
    },
    xAxis: eixoCategoria(validas.map(l => l.unidade), { axisLabel: { color: COR.tintaSecundaria, fontSize: 11, interval: 0 } }),
    yAxis: eixoValor(nome, { nameGap: 48 }),
    series: [
      {
        type: 'boxplot',
        data: validas.map(l => [l.minimo, l.q1, l.mediana, l.q3, l.maximo]),
        itemStyle: { color: 'rgba(51,140,237,0.25)', borderColor: SERIES[0], borderWidth: 1.5 },
        boxWidth: ['20%', '60%'],
      },
    ],
  };
}

export function AbaDescritivas({ contexto }: { contexto: ContextoPainel }) {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
  const indicadores = useIndicadores();
  const indicadorValidado = validarContraCarregados(filtros.indicador, indicadores.isSuccess, v => indicadores.data?.some(i => i.cod_indicador === v) ?? false);
  const indicador = indicadorValidado.valor ?? INDICADOR_PADRAO;
  const nomeIndicador = (cod: string) => indicadores.data?.find(i => i.cod_indicador === cod)?.nome_indicador ?? cod;

  const estatisticas = useEstatisticas({ indicador, unidade_agrupamento: filtros.unidade, ano: contexto.ano });
  const ehTaxa = indicador === INDICADOR_PADRAO;
  const serie = useSerieEstatisticas(INDICADOR_PADRAO, 'regiao', ehTaxa ? contexto.anosComY : []);
  const agregados = useAgregados({ unidade_agrupamento: 'municipio', pop_minima: POP_MINIMA, ano: contexto.ano });

  const pEst = estatisticas.data?.parametros;
  const opcaoBox = useMemo(
    () => (estatisticas.data ? opcaoBoxplot(estatisticas.data.dados, nomeIndicador(estatisticas.data.parametros.indicador)) : null),
    // nomeIndicador depende só da lista de indicadores
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [estatisticas.data, indicadores.data],
  );

  // Série: mediana por região em cada ano (só a taxa tem série)
  const serieOk = serie.length > 0 && serie.every(q => q.isSuccess);
  const tabelaSerie = useMemo(() => {
    if (!serieOk) return null;
    const regioes = [...new Set(serie.flatMap(q => q.data?.dados.map(d => d.unidade) ?? []))].sort();
    const anos = serie.map(q => q.data?.parametros.ano ?? 0);
    const valor = (ano: number, regiao: string) => serie.find(q => q.data?.parametros.ano === ano)?.data?.dados.find(d => d.unidade === regiao)?.mediana ?? null;
    return { regioes, anos, valor };
  }, [serie, serieOk]);
  const opcaoSerie = useMemo<EChartsCoreOption | null>(() => {
    if (!tabelaSerie) return null;
    return {
      animation: false,
      grid: { left: 56, right: 20, top: 36, bottom: 32 },
      legend: legendaPadrao(),
      tooltip: { trigger: 'axis', ...tooltipEscuro(), valueFormatter: (v: number) => fmt(v, 1) },
      xAxis: eixoCategoria(tabelaSerie.anos.map(String)),
      yAxis: eixoValor('Mediana da taxa (por 100 mil)', { nameGap: 40, scale: false }),
      series: tabelaSerie.regioes.map((regiao, i) => ({
        type: 'line',
        name: regiao,
        data: tabelaSerie.anos.map(a => tabelaSerie.valor(a, regiao)),
        lineStyle: { width: 2, color: SERIES[i % SERIES.length] },
        itemStyle: { color: SERIES[i % SERIES.length] },
        symbolSize: 6,
      })),
    };
  }, [tabelaSerie]);

  // Amostra do estudo: distribuição do indicador entre os municípios com pop ≥ 100 mil
  const amostra = useMemo(() => {
    if (!agregados.data) return null;
    const linhas = agregados.data.dados.filter(d => d.cod_indicador === indicador).sort((a, b) => a.valor_agregado - b.valor_agregado);
    if (!linhas.length) return { linhas, resumo: null, opcao: null };
    const valores = linhas.map(l => l.valor_agregado);
    const n = valores.length;
    const media = valores.reduce((a, b) => a + b, 0) / n;
    const dp = Math.sqrt(valores.reduce((a, b) => a + (b - media) ** 2, 0) / Math.max(n - 1, 1));
    const quantil = (q: number) => {
      const pos = (n - 1) * q;
      const base = Math.floor(pos);
      return valores[base] + (valores[Math.min(base + 1, n - 1)] - valores[base]) * (pos - base);
    };
    const [min, max] = [valores[0], valores[n - 1]];
    const largura = (max - min) / N_CLASSES || 1;
    const contagens = Array.from({ length: N_CLASSES }, () => 0);
    valores.forEach(v => { contagens[Math.min(Math.floor((v - min) / largura), N_CLASSES - 1)] += 1; });
    const rotulos = contagens.map((_, i) => `${fmt(min + i * largura, 1)}–${fmt(min + (i + 1) * largura, 1)}`);
    const opcao: EChartsCoreOption = {
      animation: false,
      grid: { left: 48, right: 16, top: 16, bottom: 56 },
      tooltip: { trigger: 'axis', ...tooltipEscuro(), formatter: (p: { name: string; value: number }[]) => `${tituloTooltipHtml(p[0].name)}${p[0].value} municípios` },
      xAxis: eixoCategoria(rotulos, { axisLabel: { color: COR.tintaSecundaria, fontSize: 10, rotate: 40 } }),
      yAxis: eixoValor('Municípios', { scale: false, nameGap: 32 }),
      series: [{ type: 'bar', data: contagens, barCategoryGap: '8%', itemStyle: { color: SERIES[0], borderRadius: [4, 4, 0, 0] } }],
    };
    return { linhas, resumo: { n, media, dp, mediana: quantil(0.5), q1: quantil(0.25), q3: quantil(0.75), min, max }, opcao };
  }, [agregados.data, indicador]);

  const nomeAtual = nomeIndicador(indicador);

  return (
    <div className="space-y-6">
      <LinhaControles>
        <Seletor
          rotulo="Indicador"
          valor={indicador}
          largura="w-72"
          opcoes={(indicadores.data ?? [{ cod_indicador: indicador, nome_indicador: indicador }]).map(i => ({ valor: i.cod_indicador, rotulo: i.nome_indicador }))}
          aoMudar={v => definirFiltros({ indicador: v === INDICADOR_PADRAO ? null : v })}
          desabilitado={!indicadores.isSuccess}
        />
        <Seletor
          rotulo="Agrupar por"
          valor={filtros.unidade}
          largura="w-28"
          opcoes={[{ valor: 'regiao', rotulo: 'Região' }, { valor: 'uf', rotulo: 'UF' }] as const}
          aoMudar={v => definirFiltros({ unidade: v })}
        />
        {indicadores.data && (
          <p className="text-xs text-slate-400 max-w-xl">
            {indicadores.data.find(i => i.cod_indicador === indicador)?.explicacao_indicador}
            {indicadores.data.find(i => i.cod_indicador === indicador)?.fonte_indicador && (
              <span className="text-slate-500"> Fonte: {indicadores.data.find(i => i.cod_indicador === indicador)?.fonte_indicador}.</span>
            )}
          </p>
        )}
      </LinhaControles>

      {estatisticas.isError && <MensagemErro texto={mensagemErroApi(estatisticas.error, 'Falha ao carregar as estatísticas.')} />}
      <PainelGrafico
        Icone={BarChart3}
        classeIcone="text-sky-400"
        titulo={pEst ? `${nomeIndicador(pEst.indicador)} por ${NOME_UNIDADE[pEst.unidade_agrupamento]} (${pEst.ano})` : 'Distribuição'}
        subtitulo="Todos os municípios com o dado no ano (não só os da amostra do estudo). Caixa: quartis; linha: mediana; hastes: mínimo e máximo."
        altura="420px"
        sobreposicao={estatisticas.isFetching && <OverlayCarregandoPainel classeSpinner="text-sky-400" />}
        tabela={
          estatisticas.data && (
            <TabelaSimples
              cabecalho={['Unidade', 'Mín.', 'Q1', 'Mediana', 'Q3', 'Máx.', 'Média', 'DP']}
              linhas={estatisticas.data.dados.map(l => [l.unidade, fmt(l.minimo, 2), fmt(l.q1, 2), fmt(l.mediana, 2), fmt(l.q3, 2), fmt(l.maximo, 2), fmt(l.media, 2), fmt(l.desvio_padrao, 2)])}
            />
          )
        }
      >
        {opcaoBox && <Grafico opcao={opcaoBox} rotulo={`Boxplot de ${nomeAtual} por ${NOME_UNIDADE[filtros.unidade]}`} />}
      </PainelGrafico>

      <div className="grid gap-6 lg:grid-cols-2">
        <PainelGrafico
          Icone={Sigma}
          classeIcone="text-sky-400"
          titulo={`Amostra do estudo (${agregados.data?.parametros.ano ?? contexto.ano})`}
          subtitulo={`${nomeAtual}: municípios com ${fmtInteiro(POP_MINIMA)} habitantes ou mais.`}
          altura="360px"
          sobreposicao={agregados.isFetching && <OverlayCarregandoPainel classeSpinner="text-sky-400" />}
          tabela={
            amostra?.linhas.length ? (
              <TabelaSimples
                cabecalho={['Município', 'Valor']}
                linhas={[...amostra.linhas.slice(-10).reverse(), ...amostra.linhas.slice(0, 10).reverse()].map(l => [l.unidade, fmt(l.valor_agregado, 2)])}
                rodape="Os 10 maiores e os 10 menores valores."
              />
            ) : undefined
          }
        >
          {amostra?.opcao ? (
            <Grafico opcao={amostra.opcao} rotulo={`Histograma de ${nomeAtual} na amostra`} />
          ) : (
            <p className="p-4 text-sm text-slate-500">{agregados.isError ? mensagemErroApi(agregados.error, 'Falha ao carregar a amostra.') : 'Sem dados deste indicador na amostra.'}</p>
          )}
        </PainelGrafico>

        <div className="space-y-6">
          {amostra?.resumo && (
            <GradeMetricas
              itens={[
                { rotulo: 'Municípios', valor: fmtInteiro(amostra.resumo.n) },
                { rotulo: 'Média', valor: fmt(amostra.resumo.media, 2), nota: `DP ${fmt(amostra.resumo.dp, 2)}` },
                { rotulo: 'Mediana', valor: fmt(amostra.resumo.mediana, 2), nota: `Q1 ${fmt(amostra.resumo.q1, 2)} · Q3 ${fmt(amostra.resumo.q3, 2)}` },
                { rotulo: 'Mínimo', valor: fmt(amostra.resumo.min, 2) },
                { rotulo: 'Máximo', valor: fmt(amostra.resumo.max, 2) },
              ]}
            />
          )}
          {ehTaxa && (
            <PainelGrafico
              Icone={LineChart}
              classeIcone="text-sky-400"
              titulo="Taxa de MVI, 2008–2022"
              subtitulo="Mediana entre todos os municípios de cada região, por ano."
              altura="300px"
              sobreposicao={serie.some(q => q.isFetching) && <OverlayCarregandoPainel classeSpinner="text-sky-400" />}
              tabela={
                tabelaSerie && (
                  <TabelaSimples
                    cabecalho={['Ano', ...tabelaSerie.regioes]}
                    linhas={tabelaSerie.anos.map(a => [a, ...tabelaSerie.regioes.map(r => fmt(tabelaSerie.valor(a, r), 1))])}
                  />
                )
              }
            >
              {opcaoSerie && <Grafico opcao={opcaoSerie} rotulo="Mediana da taxa de MVI por região, 2008 a 2022" />}
            </PainelGrafico>
          )}
        </div>
      </div>
    </div>
  );
}
