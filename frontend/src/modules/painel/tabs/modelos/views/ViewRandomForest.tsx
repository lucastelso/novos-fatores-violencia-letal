import { useMemo } from 'react';
import { BarChartHorizontal, CalendarRange, LineChart, ScatterChart } from 'lucide-react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoBarrasComErro, opcaoObservadoPrevisto } from '../../../../../shared/charts/opcoes';
import { COR, SERIES, eixoCategoria, eixoValor, legendaPadrao, tooltipEscuro } from '../../../../../shared/charts/temaEcharts';
import { PainelGrafico } from '../../../../../shared/components/cards/PainelGrafico';
import { LinhaControles, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { linhaMoran } from '../../../../../shared/components/estatistica/testes';
import { Bloco, GradeMetricas, ListaRessalvas, TabelaSimples, TabelaTestes } from '../../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtPct } from '../../../../../shared/utils/formatadores';
import { useOtimizacaoRF, useOtimizacoesRF, useRandomForest } from '../../../api/consultas';
import { FATORES_PCA, nomeFator } from '../../../schemas/comum.schema';
import type { PayloadRF } from '../../../schemas/modelos.schema';
import type { PropsView } from './tipos';

export function ViewRandomForest({ contexto, filtros, definirFiltros }: PropsView) {
  const payload: PayloadRF = { ano_referencia: contexto.ano, ajuste_pca: contexto.ajuste, hiperparametros: filtros.hiper, k_vizinhos: filtros.k };
  const consulta = useRandomForest(payload, contexto.ajuste !== null);
  const r = consulta.data?.dados;

  const graficos = useMemo(() => {
    if (!r) return null;
    const particao = r.particao_tcc.observado_previsto;
    // Na partição do TCC, treino e teste em séries separadas (legenda + cor); a reta identidade fica
    const yyParticao = opcaoObservadoPrevisto(particao.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade })));
    const series = (yyParticao.series as Record<string, unknown>[]).slice(0, 1);
    const conjuntos = [
      { nome: `Treino (${r.particao_tcc.n_treino})`, cor: SERIES[0], dados: particao.filter(d => d.conjunto === 'treino') },
      { nome: `Teste (${r.particao_tcc.n_teste})`, cor: SERIES[1], dados: particao.filter(d => d.conjunto === 'teste') },
    ];
    yyParticao.series = [
      ...series,
      ...conjuntos.map(c => ({
        type: 'scatter',
        name: c.nome,
        data: c.dados.map(d => [d.previsto, d.observado, d.unidade]),
        symbolSize: 8,
        itemStyle: { color: c.cor, opacity: 0.85, borderColor: '#020617', borderWidth: 1 },
      })),
    ];
    yyParticao.legend = { ...legendaPadrao(), data: conjuntos.map(c => c.nome) };
    yyParticao.grid = { left: 56, right: 20, top: 32, bottom: 48 };

    const importancias = [...r.importancias].sort((a, b) => b.permutacao - a.permutacao);
    const pdp = r.dependencia_parcial.find(d => d.fator === filtros.pdp) ?? r.dependencia_parcial[0];
    const opcaoPdp: EChartsCoreOption | null = pdp
      ? {
          animation: false,
          grid: { left: 56, right: 20, top: 16, bottom: 44 },
          tooltip: { trigger: 'axis', ...tooltipEscuro(), valueFormatter: (v: number) => fmt(v, 2) },
          xAxis: eixoValor(`Escore do fator ${nomeFator(pdp.fator)}`, { nameGap: 28 }),
          yAxis: eixoValor('Taxa prevista média', { nameGap: 40 }),
          series: [{ type: 'line', data: pdp.grade.map((g, i) => [g, pdp.media[i]]), showSymbol: false, lineStyle: { width: 2, color: SERIES[0] } }],
        }
      : null;
    const temporal = r.validacao_temporal;
    const opcaoTemporal: EChartsCoreOption = {
      animation: false,
      grid: { left: 56, right: 20, top: 36, bottom: 32 },
      legend: legendaPadrao(),
      tooltip: { trigger: 'axis', ...tooltipEscuro(), valueFormatter: (v: number) => fmt(v, 3) },
      xAxis: eixoCategoria(temporal.map(t => String(t.ano))),
      yAxis: eixoValor('R² contra a taxa do ano', { nameGap: 40 }),
      series: [
        { type: 'line', name: 'Modelo da partição do TCC', data: temporal.map(t => t.r_quadrado_particao_tcc), lineStyle: { width: 2, color: SERIES[0] }, itemStyle: { color: SERIES[0] }, symbolSize: 6 },
        { type: 'line', name: 'Modelo com os n municípios', data: temporal.map(t => t.r_quadrado_modelo_completo), lineStyle: { width: 2, color: SERIES[1] }, itemStyle: { color: SERIES[1] }, symbolSize: 6 },
        { type: 'line', data: [], markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: COR.eixo, type: 'solid' }, data: [{ yAxis: 0 }] } },
      ],
    };
    return {
      yy:
        filtros.vistaRf === 'particao'
          ? yyParticao
          : opcaoObservadoPrevisto(r.fora_amostra.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade }))),
      importancia: opcaoBarrasComErro(
        importancias.map(i => nomeFator(i.fator)),
        [{ nome: 'Permutação', cor: SERIES[0], valores: importancias.map(i => i.permutacao), erros: importancias.map(i => i.permutacao_dp) }],
        'Queda do R² fora da amostra ao embaralhar o fator',
        v => fmt(v, 3),
      ),
      pdp: opcaoPdp,
      temporal: opcaoTemporal,
      importancias,
      pdpAtual: pdp,
    };
  }, [r, filtros.vistaRf, filtros.pdp]);

  const sobreposicao = consulta.isFetching && <OverlayCarregandoPainel classeSpinner="text-amber-400" />;
  const espacial = r?.fora_amostra.autocorrelacao_espacial;
  // Otimizações gravadas pela CLI (CV aninhada); o detalhe é o da padrão do ano
  const otimizacoes = useOtimizacoesRF();
  const padrao = otimizacoes.data?.find(o => o.eh_padrao && o.ano_dados === contexto.ano) ?? null;
  const detalhe = useOtimizacaoRF(padrao?.cod_otimizacao ?? null);
  const externo = detalhe.data?.resultado.externo;

  return (
    <div className="space-y-6">
      <LinhaControles>
        <Seletor
          rotulo="Hiperparâmetros"
          valor={filtros.hiper}
          largura="w-56"
          opcoes={[{ valor: 'tcc', rotulo: 'Do modelo do TCC' }, { valor: 'otimizado', rotulo: 'Otimizados (CV aninhada)' }] as const}
          aoMudar={v => definirFiltros({ hiper: v })}
        />
        <Seletor
          rotulo="Previsões no gráfico"
          valor={filtros.vistaRf}
          largura="w-56"
          opcoes={[{ valor: 'fora', rotulo: 'Fora da amostra (CV 5×3)' }, { valor: 'particao', rotulo: 'Partição 94/6 do TCC' }] as const}
          aoMudar={v => definirFiltros({ vistaRf: v })}
        />
        <Seletor rotulo="Vizinhos (Moran)" valor={filtros.k} largura="w-28" opcoes={[4, 5, 6, 8, 10].map(k => ({ valor: k, rotulo: String(k) }))} aoMudar={v => definirFiltros({ k: v })} />
      </LinhaControles>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao ajustar o random forest.')} />}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <PainelGrafico
          Icone={ScatterChart}
          classeIcone="text-amber-400"
          titulo="Observado × previsto"
          subtitulo={
            filtros.vistaRf === 'fora'
              ? 'Cada município previsto por um modelo que não o viu (média das 3 repetições). Escala da taxa.'
              : 'Partição do TCC: 94% no treino, 6% no teste (o R² de teste usa só os 17 municípios do teste).'
          }
          altura="480px"
          sobreposicao={sobreposicao}
          tabela={r && <TabelaSimples cabecalho={['Município', 'Observado', 'Previsto fora da amostra']} linhas={r.fora_amostra.observado_previsto.map(d => [d.unidade, fmt(d.observado, 2), fmt(d.previsto, 2)])} />}
        >
          {graficos && <Grafico opcao={graficos.yy} rotulo="Taxa observada contra a prevista pelo random forest" />}
        </PainelGrafico>

        <div className="space-y-4">
          {r && (
            <GradeMetricas
              itens={[
                { rotulo: 'R² dentro da amostra', valor: fmt(r.dentro_amostra.r_quadrado, 3), nota: 'aderência, não previsão' },
                { rotulo: 'R² fora (folds)', valor: fmt(r.fora_amostra.folds.r_quadrado.media, 3), nota: `± ${fmt(r.fora_amostra.folds.r_quadrado.dp, 3)}` },
                { rotulo: 'R² fora (empilhado)', valor: fmt(r.fora_amostra.oof.r_quadrado, 3), nota: `RMSE ${fmt(r.fora_amostra.oof.rmse, 2)}` },
                { rotulo: 'Partição do TCC', valor: fmt(r.particao_tcc.teste.r_quadrado, 3), nota: `teste; treino ${fmt(r.particao_tcc.r_quadrado_treino, 3)}` },
                { rotulo: 'Hiperparâmetros', valor: r.metadados.origem_hiperparametros === 'tcc' ? 'TCC' : 'Otimizados', nota: r.metadados.cod_otimizacao ?? `scikit-learn ${r.metadados.versao_sklearn}` },
                { rotulo: 'Municípios', valor: String(r.metadados.n), nota: r.metadados.ajuste_pca },
              ]}
            />
          )}
          {espacial && (
            <Bloco titulo="Dependência espacial (resíduos fora da amostra)">
              <TabelaTestes testes={[linhaMoran('resíduos fora da amostra', espacial.residuos), linhaMoran('taxa observada', espacial.y)]} />
            </Bloco>
          )}
          {r && (
            <Bloco titulo="Hiperparâmetros usados">
              <TabelaSimples cabecalho={['Parâmetro', 'Valor']} linhas={Object.entries(r.metadados.hiperparametros).map(([k, v]) => [k, typeof v === 'number' ? fmt(v, Number.isInteger(v) ? 0 : 3) : String(v)])} />
            </Bloco>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <PainelGrafico
          Icone={BarChartHorizontal}
          classeIcone="text-amber-400"
          titulo="Importância dos fatores"
          subtitulo="Por permutação, fora da amostra (média ± dp). Não tem direção nem é efeito causal; fatores correlacionados dividem a importância."
          altura="300px"
          sobreposicao={sobreposicao}
          tabela={
            graficos && (
              <TabelaSimples
                cabecalho={['Fator', 'Permutação', 'DP', 'Impureza', 'Impureza (TCC)']}
                linhas={graficos.importancias.map(i => [nomeFator(i.fator), fmt(i.permutacao, 3), fmt(i.permutacao_dp, 3), fmtPct(i.impureza), fmtPct(i.impureza_particao_tcc)])}
                rodape="Impureza: redução média do erro nas divisões (no modelo do TCC, Tabela 11)."
              />
            )
          }
        >
          {graficos && <Grafico opcao={graficos.importancia} rotulo="Importância por permutação de cada fator" />}
        </PainelGrafico>

        <PainelGrafico
          Icone={LineChart}
          classeIcone="text-amber-400"
          titulo={`Dependência parcial: ${nomeFator(graficos?.pdpAtual?.fator ?? filtros.pdp)}`}
          subtitulo="Taxa prevista média quando só este fator varia. Com fatores correlacionados, mistura combinações improváveis."
          altura="300px"
          sobreposicao={sobreposicao}
          tabela={graficos?.pdpAtual && <TabelaSimples cabecalho={['Escore', 'Taxa prevista média']} linhas={graficos.pdpAtual.grade.map((g, i) => [fmt(g, 2), fmt(graficos.pdpAtual?.media[i], 2)])} />}
        >
          {graficos?.pdp && <Grafico opcao={graficos.pdp} rotulo="Dependência parcial da taxa prevista no fator" />}
        </PainelGrafico>
      </div>
      <div className="flex justify-end -mt-4">
        <Seletor rotulo="Fator da dependência parcial" valor={filtros.pdp} largura="w-56" opcoes={FATORES_PCA.map(f => ({ valor: f, rotulo: nomeFator(f) }))} aoMudar={v => definirFiltros({ pdp: v })} />
      </div>

      <PainelGrafico
        Icone={CalendarRange}
        classeIcone="text-amber-400"
        titulo="“Validação temporal” do TCC"
        subtitulo="O modelo de 2010 contra a taxa de outros anos, com os mesmos municípios e os fatores de 2010: mede a persistência da taxa, não previsão (os anos anteriores a 2010 têm R² parecido)."
        altura="300px"
        sobreposicao={sobreposicao}
        tabela={r && <TabelaSimples cabecalho={['Ano', 'Municípios', 'Partição do TCC', 'Modelo completo']} linhas={r.validacao_temporal.map(t => [t.ano, t.n, fmt(t.r_quadrado_particao_tcc, 3), fmt(t.r_quadrado_modelo_completo, 3)])} />}
      >
        {graficos && <Grafico opcao={graficos.temporal} rotulo="R² do modelo de 2010 contra a taxa de cada ano" />}
      </PainelGrafico>

      {otimizacoes.data && otimizacoes.data.length > 0 && (
        <Bloco titulo="Otimização dos hiperparâmetros (busca aleatória com validação cruzada aninhada, gravada pela linha de comando)">
          <TabelaSimples
            colunasTexto={[2]}
            cabecalho={['Otimização', 'Ano', 'Especificação', 'Configurações', 'R² fora (folds externos)', 'R² da CV da escolha', 'Duração']}
            linhas={otimizacoes.data.map(o => [
              `${o.cod_otimizacao}${o.eh_padrao ? ' (padrão)' : ''}`,
              o.ano_dados,
              o.especificacao,
              o.n_iter,
              `${fmt(o.r2_externo_media, 3)} ± ${fmt(o.r2_externo_dp, 3)}`,
              fmt(o.r2_cv_completo, 3),
              `${fmt(o.duracao_s / 60, 1)} min`,
            ])}
            rodape="O R² dos folds externos estima o procedimento inteiro (a escolha refeita sem ver o teste); o da CV da escolha é otimista, porque a mesma CV escolheu a configuração."
          />
          {externo && (
            <div className="grid gap-4 lg:grid-cols-2 mt-4">
              <TabelaSimples
                cabecalho={['Fold externo', 'R²', 'RMSE', 'max_features', 'min_samples_leaf', 'ccp_alpha']}
                linhas={externo.por_fold.map(f => [
                  f.fold.replace('externo_', ''),
                  fmt(f.r_quadrado, 3),
                  fmt(f.rmse, 2),
                  String(f.hiperparametros.max_features ?? '-'),
                  String(f.hiperparametros.min_samples_leaf ?? '-'),
                  typeof f.hiperparametros.ccp_alpha === 'number' ? fmt(f.hiperparametros.ccp_alpha, 3) : '-',
                ])}
                rodape="Cada fold externo escolheu uma configuração diferente: a superfície de desempenho é plana."
              />
              <TabelaSimples
                cabecalho={['#', 'RMSE (média ± dp)', 'R²', 'n_estimators', 'max_depth', 'max_features']}
                linhas={(detalhe.data?.resultado.ranking ?? []).slice(0, 5).map(c => [
                  c.posicao,
                  `${fmt(c.rmse_media, 3)} ± ${fmt(c.rmse_dp, 2)}`,
                  fmt(c.r_quadrado_media, 3),
                  String(c.hiperparametros.n_estimators ?? '-'),
                  String(c.hiperparametros.max_depth ?? '-'),
                  String(c.hiperparametros.max_features ?? '-'),
                ])}
                rodape="As cinco melhores configurações na CV do conjunto completo."
              />
            </div>
          )}
        </Bloco>
      )}

      {r && (
        <Bloco titulo="Ressalvas">
          <ListaRessalvas ressalvas={r.ressalvas} />
        </Bloco>
      )}
    </div>
  );
}
