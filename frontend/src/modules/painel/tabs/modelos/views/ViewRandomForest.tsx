import { useMemo } from 'react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoBarrasComErro, opcaoObservadoPrevisto } from '../../../../../shared/charts/opcoes';
import { NEUTRO, SERIES, eixoCategoria, eixoValor, legendaPadrao, tooltipBase } from '../../../../../shared/charts/temaEcharts';
import { BarraFiltros, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { BotaoDetalhe, BotaoRessalvas } from '../../../../../shared/components/estatistica/Ressalvas';
import { NotaMoran } from '../../../../../shared/components/estatistica/Resultados';
import { Bloco, TabelaSimples, TabelaTestes } from '../../../../../shared/components/estatistica/Tabelas';
import { linhaMoran } from '../../../../../shared/components/estatistica/testes';
import { GradeKpi } from '../../../../../shared/components/ui/Kpi';
import { Painel } from '../../../../../shared/components/ui/Painel';
import { regiaoDoCodigo, useCoresRegiao } from '../../../../../shared/regioes';
import { fmt, fmtPct } from '../../../../../shared/utils/formatadores';
import { useOtimizacaoRF, useOtimizacoesRF, useRandomForest } from '../../../api/consultas';
import { FATORES_PCA, nomeFator } from '../../../schemas/comum.schema';
import type { DetalheOtimizacaoRF, OtimizacaoRF, PayloadRF } from '../../../schemas/modelos.schema';
import type { PropsView } from './tipos';

const valorHiper = (v: unknown) => (typeof v === 'number' ? fmt(v, Number.isInteger(v) ? 0 : 3) : String(v ?? '-'));

/** Otimizações gravadas pela CLI (CV aninhada) e o detalhe da padrão do ano. */
function DetalheOtimizacoes({ otimizacoes, detalhe }: { otimizacoes: OtimizacaoRF[]; detalhe: DetalheOtimizacaoRF | undefined }) {
  const externo = detalhe?.resultado.externo;
  return (
    <div className="space-y-5">
      <TabelaSimples
        colunasTexto={[2]}
        cabecalho={['Otimização', 'Ano', 'Especificação', 'Configurações', 'R² fora (folds externos)', 'R² da CV da escolha', 'Duração']}
        linhas={otimizacoes.map(o => [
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
        <div className="grid gap-5 lg:grid-cols-2">
          <TabelaSimples
            cabecalho={['Fold externo', 'R²', 'RMSE', 'max_features', 'min_samples_leaf', 'ccp_alpha']}
            linhas={externo.por_fold.map(f => [
              f.fold.replace('externo_', ''),
              fmt(f.r_quadrado, 3),
              fmt(f.rmse, 2),
              valorHiper(f.hiperparametros.max_features),
              valorHiper(f.hiperparametros.min_samples_leaf),
              valorHiper(f.hiperparametros.ccp_alpha),
            ])}
            rodape="Cada fold externo escolheu uma configuração diferente: a superfície de desempenho é plana."
          />
          <TabelaSimples
            cabecalho={['#', 'RMSE (média ± dp)', 'R²', 'n_estimators', 'max_depth', 'max_features']}
            linhas={(detalhe?.resultado.ranking ?? []).slice(0, 5).map(c => [
              c.posicao,
              `${fmt(c.rmse_media, 3)} ± ${fmt(c.rmse_dp, 2)}`,
              fmt(c.r_quadrado_media, 3),
              valorHiper(c.hiperparametros.n_estimators),
              valorHiper(c.hiperparametros.max_depth),
              valorHiper(c.hiperparametros.max_features),
            ])}
            rodape="As cinco melhores configurações na CV do conjunto completo."
          />
        </div>
      )}
    </div>
  );
}

export function ViewRandomForest({ contexto, filtros, definirFiltros }: PropsView) {
  const porRegiao = useCoresRegiao(e => e.ativo);
  const payload: PayloadRF = { ano_referencia: contexto.ano, ajuste_pca: contexto.ajuste, hiperparametros: filtros.hiper, k_vizinhos: filtros.k };
  const consulta = useRandomForest(payload, contexto.ajuste !== null);
  const r = consulta.data?.dados;

  const graficos = useMemo(() => {
    if (!r) return null;
    const particao = r.particao_tcc.observado_previsto;
    // Na partição do TCC, a cor é o conjunto (treino ou teste); a reta identidade fica
    const yyParticao = opcaoObservadoPrevisto(particao.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade })));
    const reta = (yyParticao.series as Record<string, unknown>[]).slice(0, 1);
    const conjuntos = [
      { nome: `Treino (${r.particao_tcc.n_treino})`, cor: SERIES[0], simbolo: 'circle', dados: particao.filter(d => d.conjunto === 'treino') },
      { nome: `Teste (${r.particao_tcc.n_teste})`, cor: SERIES[1], simbolo: 'diamond', dados: particao.filter(d => d.conjunto === 'teste') },
    ];
    yyParticao.series = [
      ...reta,
      ...conjuntos.map(c => ({
        type: 'scatter',
        name: c.nome,
        data: c.dados.map(d => [d.previsto, d.observado, d.unidade]),
        symbol: c.simbolo,
        symbolSize: c.simbolo === 'diamond' ? 11 : 8,
        itemStyle: { color: c.cor, opacity: 0.85 },
      })),
    ];
    yyParticao.legend = { ...legendaPadrao(), data: conjuntos.map(c => c.nome) };
    yyParticao.grid = { left: 56, right: 20, top: 36, bottom: 48 };

    const importancias = [...r.importancias].sort((a, b) => b.permutacao - a.permutacao);
    const pdp = r.dependencia_parcial.find(d => d.fator === filtros.pdp) ?? r.dependencia_parcial[0];
    const opcaoPdp: EChartsCoreOption | null = pdp
      ? {
          animation: false,
          grid: { left: 56, right: 20, top: 16, bottom: 44 },
          tooltip: { trigger: 'axis', ...tooltipBase(), valueFormatter: (v: number) => fmt(v, 2) },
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
      tooltip: { trigger: 'axis', ...tooltipBase(), valueFormatter: (v: number) => fmt(v, 3) },
      xAxis: eixoCategoria(temporal.map(t => String(t.ano))),
      yAxis: eixoValor('R² contra a taxa do ano', { nameGap: 40 }),
      series: [
        { type: 'line', name: 'Modelo da partição do TCC', data: temporal.map(t => t.r_quadrado_particao_tcc), lineStyle: { width: 2, color: SERIES[0] }, itemStyle: { color: SERIES[0] }, symbolSize: 8 },
        { type: 'line', name: 'Modelo com os n municípios', data: temporal.map(t => t.r_quadrado_modelo_completo), lineStyle: { width: 2, color: SERIES[1] }, itemStyle: { color: SERIES[1] }, symbol: 'diamond', symbolSize: 9 },
        { type: 'line', data: [], markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: NEUTRO, type: 'solid' }, data: [{ yAxis: 0 }] } },
      ],
    };
    return {
      yy:
        filtros.vistaRf === 'particao'
          ? yyParticao
          : opcaoObservadoPrevisto(r.fora_amostra.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade, regiao: regiaoDoCodigo(d.cod_ibge) })), porRegiao),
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
  }, [r, filtros.vistaRf, filtros.pdp, porRegiao]);

  const overlay = consulta.isFetching ? <OverlayCarregandoPainel /> : undefined;
  const espacial = r?.fora_amostra.autocorrelacao_espacial;
  const otimizacoes = useOtimizacoesRF();
  const padrao = otimizacoes.data?.find(o => o.eh_padrao && o.ano_dados === contexto.ano) ?? null;
  const detalhe = useOtimizacaoRF(padrao?.cod_otimizacao ?? null);

  return (
    <div className="space-y-5">
      <BarraFiltros
        avancado={<Seletor rotulo="Vizinhos no I de Moran" valor={filtros.k} largura="w-28" opcoes={[4, 5, 6, 8, 10].map(k => ({ valor: k, rotulo: String(k) }))} aoMudar={v => definirFiltros({ k: v })} />}
      >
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
        <Seletor rotulo="Fator da dependência parcial" valor={filtros.pdp} largura="w-56" opcoes={FATORES_PCA.map(f => ({ valor: f, rotulo: nomeFator(f) }))} aoMudar={v => definirFiltros({ pdp: v })} />
        <div className="flex items-end gap-2">
          {r && (
            <BotaoDetalhe rotulo="Hiperparâmetros usados" titulo="Hiperparâmetros do random forest" largura="max-w-2xl">
              <TabelaSimples cabecalho={['Parâmetro', 'Valor']} linhas={Object.entries(r.metadados.hiperparametros).map(([k, v]) => [k, valorHiper(v)])} rodape={`scikit-learn ${r.metadados.versao_sklearn}.`} />
            </BotaoDetalhe>
          )}
          {otimizacoes.data && otimizacoes.data.length > 0 && (
            <BotaoDetalhe rotulo="Otimizações" titulo="Otimização dos hiperparâmetros (busca aleatória com validação cruzada aninhada)" largura="max-w-6xl">
              <DetalheOtimizacoes otimizacoes={otimizacoes.data} detalhe={detalhe.data} />
            </BotaoDetalhe>
          )}
          {r && <BotaoRessalvas ressalvas={r.ressalvas} />}
        </div>
      </BarraFiltros>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao ajustar o random forest.')} />}

      {r && (
        <GradeKpi
          colunas="lg:grid-cols-6"
          itens={[
            { rotulo: 'R² dentro da amostra', valor: fmt(r.dentro_amostra.r_quadrado, 3), nota: 'aderência, não previsão', ajuda: 'r2' },
            { rotulo: 'R² fora da amostra', valor: fmt(r.fora_amostra.folds.r_quadrado.media, 3), nota: `± ${fmt(r.fora_amostra.folds.r_quadrado.dp, 3)} nos folds`, ajuda: 'r2_fora', destaque: true },
            { rotulo: 'R² fora (empilhado)', valor: fmt(r.fora_amostra.oof.r_quadrado, 3), nota: `RMSE ${fmt(r.fora_amostra.oof.rmse, 2)}`, ajuda: 'oof' },
            { rotulo: 'Partição do TCC (teste)', valor: fmt(r.particao_tcc.teste.r_quadrado, 3), nota: `${r.particao_tcc.n_teste} municípios; treino ${fmt(r.particao_tcc.r_quadrado_treino, 3)}` },
            { rotulo: 'Hiperparâmetros', valor: r.metadados.origem_hiperparametros === 'tcc' ? 'TCC' : 'Otimizados', nota: r.metadados.cod_otimizacao ?? `scikit-learn ${r.metadados.versao_sklearn}` },
            { rotulo: 'Municípios', valor: String(r.metadados.n), nota: r.metadados.ajuste_pca },
          ]}
        />
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Painel
          titulo="Observado × previsto"
          subtitulo={
            filtros.vistaRf === 'fora'
              ? 'Cada município previsto por um modelo que não o viu (média das 3 repetições). Escala da taxa.'
              : 'Partição do TCC: 94% no treino, 6% no teste (o R² de teste usa só os municípios do teste).'
          }
          altura="h-[520px]"
          regioes={filtros.vistaRf === 'fora'}
          sobreposicao={overlay}
          tabela={r && <TabelaSimples cabecalho={['Município', 'Observado', 'Previsto fora da amostra']} linhas={r.fora_amostra.observado_previsto.map(d => [d.unidade, fmt(d.observado, 2), fmt(d.previsto, 2)])} />}
        >
          {graficos && <Grafico opcao={graficos.yy} rotulo="Taxa observada contra a prevista pelo random forest" />}
        </Painel>

        <div className="space-y-5">
          <Painel
            titulo="Importância dos fatores"
            ajuda="permutacao"
            subtitulo="Por permutação, fora da amostra (média ± dp). Sem direção e sem efeito causal."
            altura="h-[260px]"
            sobreposicao={overlay}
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
          </Painel>
          {espacial && (
            <Bloco titulo="Dependência espacial">
              <TabelaTestes testes={[linhaMoran('resíduos fora da amostra', espacial.residuos), linhaMoran('taxa observada', espacial.y)]} />
              <NotaMoran k={espacial.pesos.k} distanciaMaxima={espacial.pesos.distancia_vizinho_km.maxima} permutacoes={espacial.y.n_permutacoes} />
            </Bloco>
          )}
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <Painel
          titulo={`Dependência parcial: ${nomeFator(graficos?.pdpAtual?.fator ?? filtros.pdp)}`}
          ajuda="pdp"
          subtitulo="Taxa prevista média quando só este fator varia."
          altura="h-[320px]"
          sobreposicao={overlay}
          tabela={graficos?.pdpAtual && <TabelaSimples cabecalho={['Escore', 'Taxa prevista média']} linhas={graficos.pdpAtual.grade.map((g, i) => [fmt(g, 2), fmt(graficos.pdpAtual?.media[i], 2)])} />}
        >
          {graficos?.pdp && <Grafico opcao={graficos.pdp} rotulo="Dependência parcial da taxa prevista no fator" />}
        </Painel>
        <Painel
          titulo="“Validação temporal” do TCC"
          ajuda="validacao_temporal"
          subtitulo="O modelo de 2010 contra a taxa de outros anos: mede a persistência da taxa, não previsão."
          altura="h-[320px]"
          sobreposicao={overlay}
          tabela={r && <TabelaSimples cabecalho={['Ano', 'Municípios', 'Partição do TCC', 'Modelo completo']} linhas={r.validacao_temporal.map(t => [t.ano, t.n, fmt(t.r_quadrado_particao_tcc, 3), fmt(t.r_quadrado_modelo_completo, 3)])} />}
        >
          {graficos && <Grafico opcao={graficos.temporal} rotulo="R² do modelo de 2010 contra a taxa de cada ano" />}
        </Painel>
      </div>
    </div>
  );
}
