import { useMemo } from 'react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoIntervalos, opcaoObservadoPrevisto, opcaoQQ, opcaoResiduos } from '../../../../../shared/charts/opcoes';
import { BarraFiltros, CaixasSelecao, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { BotaoRessalvas } from '../../../../../shared/components/estatistica/Ressalvas';
import { NotaMoran, TabelaCoeficientes } from '../../../../../shared/components/estatistica/Resultados';
import { Bloco, TabelaSimples, TabelaTestes, type LinhaTeste } from '../../../../../shared/components/estatistica/Tabelas';
import { linhaBreuschPagan, linhaMoran, linhasNormalidade } from '../../../../../shared/components/estatistica/testes';
import { Ajuda } from '../../../../../shared/components/ui/Ajuda';
import { GradeKpi } from '../../../../../shared/components/ui/Kpi';
import { Painel } from '../../../../../shared/components/ui/Painel';
import { regiaoDoCodigo, regiaoDoRotulo, useCoresRegiao } from '../../../../../shared/regioes';
import { fmt, fmtInteiro, fmtPct } from '../../../../../shared/utils/formatadores';
import { useMultinivel } from '../../../api/consultas';
import { FATORES_PCA, nomeFator } from '../../../schemas/comum.schema';
import type { ComponentesVariancia, EfeitoGrupo, PayloadMultinivel } from '../../../schemas/modelos.schema';
import { OPCOES_TRANSFORMACAO, ROTULO_ESCALA } from '../esquema';
import type { PropsView } from './tipos';

const ROTULO_PREVISTO = {
  condicional: 'Condicional (com os efeitos de grupo), dentro da amostra',
  marginal: 'Marginal (só os fatores), dentro da amostra',
  fora: 'Fora da amostra (validação cruzada 5×3)',
} as const;

const OPCOES_GRUPO = [
  { valor: 'uf', rotulo: 'UF (2 níveis, TCC)' },
  { valor: 'regiao', rotulo: 'Região (2 níveis)' },
  { valor: 'regiao_uf', rotulo: 'Região e UF (3 níveis)' },
] as const;

/** Linhas da tabela de componentes de variância de um nível. */
const linhasComponentes = (c: ComponentesVariancia, nivel: string, nColunas: number) =>
  c.termos.map((t, i) => [
    `${nivel}: ${nomeFator(t)}`,
    fmt(c.covariancia[i][i], 4),
    fmt(c.desvios_padrao[i], 4),
    ...Array.from({ length: nColunas }, (_, j) => (j < c.correlacoes[i].length ? fmt(c.correlacoes[i][j], 3) : '')),
  ]);

const tabelaEfeitos = (efeitos: EfeitoGrupo[], termo: string, nomeGrupo: string) => (
  <TabelaSimples
    cabecalho={[nomeGrupo, 'Municípios', 'BLUP', 'IC 95%']}
    linhas={efeitos.map(g => [g.grupo, g.n_municipios, fmt(g.efeitos[termo].blup, 3), `[${fmt(g.efeitos[termo].ic_95[0], 3)}; ${fmt(g.efeitos[termo].ic_95[1], 3)}]`])}
  />
);

export function ViewMultinivel({ contexto, filtros, definirFiltros }: PropsView) {
  const porRegiao = useCoresRegiao(e => e.ativo);
  const payload: PayloadMultinivel = {
    ano_referencia: contexto.ano,
    features_x: [...FATORES_PCA],
    efeitos_aleatorios: [...filtros.inclinacoes],
    grupo: filtros.grupo,
    transformation: filtros.transf,
    reml: filtros.reml,
    test_norm: filtros.testeNorm,
    ajuste_pca: contexto.ajuste,
    k_vizinhos: filtros.k,
  };
  const consulta = useMultinivel(payload, contexto.ajuste !== null);
  const r = consulta.data?.dados;
  const p = consulta.data?.parametros;
  const tresNiveis = p?.grupo === 'regiao_uf';
  const nomeGrupo = p?.grupo === 'regiao' ? 'Região' : 'UF';

  const graficos = useMemo(() => {
    if (!r) return null;
    const pontos =
      filtros.previsto === 'fora' && r.fora_amostra
        ? r.fora_amostra.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade, regiao: regiaoDoCodigo(d.cod_ibge) }))
        : r.vetores_plot.observado_previsto.map(d => ({
            x: filtros.previsto === 'marginal' ? d.previsto_marginal : d.previsto,
            y: d.observado,
            rotulo: d.unidade,
            regiao: regiaoDoCodigo(d.cod_ibge),
          }));
    const caterpillar = (efeitos: EfeitoGrupo[], termo: string, rotuloValor: string) =>
      opcaoIntervalos(
        efeitos.map(g => ({
          rotulo: g.grupo,
          estimativa: g.efeitos[termo].blup,
          inferior: g.efeitos[termo].ic_95[0],
          superior: g.efeitos[termo].ic_95[1],
          detalhe: `${g.n_municipios} município(s)`,
          regiao: regiaoDoRotulo(g.grupo),
        })),
        rotuloValor,
        porRegiao,
      );
    return {
      yy: opcaoObservadoPrevisto(pontos, porRegiao),
      residuos: opcaoResiduos(r.vetores_plot.dispersao_residuos.map(d => ({ x: d.ajustado, y: d.residuo, rotulo: d.unidade, regiao: regiaoDoRotulo(d.unidade) })), porRegiao),
      qq: opcaoQQ(r.vetores_plot.qq_plot.map(d => ({ teorico: d.quantil_teorico, observado: d.residuo_observado }))),
      blups: r.metadados.efeitos_aleatorios.map(termo => ({
        termo,
        opcao: caterpillar(r.efeitos_grupo, termo, termo === 'Intercepto' ? 'Desvio do intercepto (escala do ajuste)' : `Desvio da inclinação de ${nomeFator(termo)}`),
      })),
      blupsRegiao: r.efeitos_grupo_superior ? caterpillar(r.efeitos_grupo_superior, 'Intercepto', 'Desvio do intercepto da região (escala do ajuste)') : null,
    };
  }, [r, filtros.previsto, porRegiao]);

  const espacial = r?.diagnosticos.autocorrelacao_espacial;
  // Nível 1 e dependência espacial numa tabela; a normalidade dos BLUPs (uma linha por teste e
  // termo, que cresce com as inclinações e o 3º nível) em outra
  const testesNivel1: LinhaTeste[] = r
    ? [
        ...linhasNormalidade(r.diagnosticos.normalidade_nivel1, ' (resíduos)'),
        linhaBreuschPagan(r.diagnosticos.heterocedasticidade),
        ...(espacial
          ? [linhaMoran('resíduos condicionais', espacial.residuos), linhaMoran('resíduos marginais', espacial.residuos_marginais), linhaMoran('taxa observada', espacial.y)]
          : []),
      ]
    : [];
  const testesBlups: LinhaTeste[] = r
    ? [
        ...Object.entries(r.diagnosticos.normalidade_nivel2).flatMap(([termo, ts]) =>
          linhasNormalidade(ts, ` · ${nomeGrupo}: ${nomeFator(termo)}`, 'efeitos normais'),
        ),
        ...Object.entries(r.diagnosticos.normalidade_nivel3 ?? {}).flatMap(([termo, ts]) =>
          linhasNormalidade(ts, ` · Região: ${nomeFator(termo)}`, 'efeitos normais'),
        ),
      ]
    : [];

  const q = r?.qualidade_ajuste;
  const fora = r?.fora_amostra;
  const overlay = consulta.isFetching ? <OverlayCarregandoPainel /> : undefined;
  const componentes = r?.parametros.componentes_variancia;
  const nCorrelacoes = componentes?.termos.length ?? 0;

  return (
    <div className="space-y-5">
      <BarraFiltros
        avancado={
          <>
            <Seletor rotulo="Estimação" valor={filtros.reml ? 'reml' : 'ml'} largura="w-56" opcoes={[{ valor: 'reml', rotulo: 'REML (TCC)' }, { valor: 'ml', rotulo: 'Máxima verossimilhança' }] as const} aoMudar={v => definirFiltros({ reml: v === 'reml' })} />
            <Seletor rotulo="Teste de normalidade" valor={filtros.testeNorm} largura="w-56" opcoes={[{ valor: 'shapiro-francia', rotulo: 'Shapiro-Francia (TCC)' }, { valor: 'shapiro-wilk', rotulo: 'Shapiro-Wilk' }] as const} aoMudar={v => definirFiltros({ testeNorm: v })} />
            <Seletor rotulo="Vizinhos no I de Moran" valor={filtros.k} largura="w-28" opcoes={[4, 5, 6, 8, 10].map(k => ({ valor: k, rotulo: String(k) }))} aoMudar={v => definirFiltros({ k: v })} />
          </>
        }
      >
        <Seletor rotulo="Níveis e grupo" valor={filtros.grupo} largura="w-56" opcoes={OPCOES_GRUPO} aoMudar={v => definirFiltros({ grupo: v })} />
        <CaixasSelecao
          rotulo={filtros.grupo === 'regiao' ? 'Inclinações aleatórias por região (nenhuma: só o intercepto)' : 'Inclinações aleatórias por UF (nenhuma: só o intercepto)'}
          valores={filtros.inclinacoes}
          opcoes={FATORES_PCA.map(f => ({ valor: f, rotulo: f === 'fator_emprego' ? `${nomeFator(f)} (TCC)` : nomeFator(f) }))}
          aoMudar={v => definirFiltros({ inclinacoes: v })}
        />
        <Seletor rotulo="Transformação de y" valor={filtros.transf} largura="w-36" opcoes={OPCOES_TRANSFORMACAO} aoMudar={v => definirFiltros({ transf: v })} />
        <Seletor
          rotulo="Previsão no gráfico"
          valor={filtros.previsto}
          largura="w-44"
          opcoes={[{ valor: 'condicional', rotulo: 'Condicional' }, { valor: 'marginal', rotulo: 'Só os fatores' }, { valor: 'fora', rotulo: 'Fora da amostra' }] as const}
          aoMudar={v => definirFiltros({ previsto: v })}
        />
        {r && <BotaoRessalvas ressalvas={r.ressalvas} />}
      </BarraFiltros>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao ajustar o modelo multinível.')} />}

      {r && q && (
        <GradeKpi
          itens={[
            {
              rotulo: 'ICC do modelo nulo',
              valor: fmtPct(q.icc.nulo.icc),
              nota: tresNiveis && q.icc.nulo.icc_superior !== null ? `região: ${fmtPct(q.icc.nulo.icc_superior)}` : `τ₀₀ ${fmt(q.icc.nulo.tau00, 3)} de ${fmt(q.icc.nulo.total, 3)}`,
              ajuda: 'icc',
            },
            {
              rotulo: 'ICC do modelo final',
              valor: fmtPct(q.icc.final.icc),
              nota: tresNiveis && q.icc.final.icc_superior !== null ? `região: ${fmtPct(q.icc.final.icc_superior)}` : `τ₀₀ ${fmt(q.icc.final.tau00, 3)} de ${fmt(q.icc.final.total, 3)}`,
              ajuda: 'icc',
            },
            { rotulo: 'R² de Nakagawa', valor: `${fmt(q.r2_nakagawa.marginal, 3)} · ${fmt(q.r2_nakagawa.condicional, 3)}`, nota: 'marginal · condicional', ajuda: 'nakagawa' },
            { rotulo: 'Pseudo-R² do TCC', valor: fmt(q.escala_taxa.condicional.corr_quadrado, 3), nota: 'corr² com ŷ condicional', ajuda: 'pseudo_r2' },
            {
              rotulo: 'R² fora da amostra',
              valor: fora ? fmt(fora.condicional.folds.r_quadrado.media, 3) : '-',
              nota: fora ? `± ${fmt(fora.condicional.folds.r_quadrado.dp, 3)} nos ${fora.particoes.n_folds * fora.particoes.n_repeticoes} folds` : undefined,
              ajuda: 'r2_fora',
              destaque: true,
            },
            { rotulo: 'R² fora, só os fatores', valor: fora ? fmt(fora.marginal.folds.r_quadrado.media, 3) : '-', nota: fora ? `± ${fmt(fora.marginal.folds.r_quadrado.dp, 3)}` : undefined, ajuda: 'r2_fora_fixos' },
            { rotulo: 'RMSE dentro · fora', valor: `${fmt(q.escala_taxa.condicional.rmse, 1)} · ${fora ? fmt(fora.condicional.folds.rmse.media, 1) : '-'}`, nota: 'escala da taxa, condicional', ajuda: 'rmse' },
            {
              rotulo: tresNiveis ? 'n · UFs · regiões' : `n · ${nomeGrupo === 'UF' ? 'UFs' : 'regiões'}`,
              valor: `${fmtInteiro(r.metadados.n_observacoes)} · ${r.metadados.n_grupos}${tresNiveis ? ` · ${r.metadados.n_grupos_superior ?? '-'}` : ''}`,
              nota: `${q.criterio}${q.criterio === 'ML' ? `, AIC ${fmt(q.aic, 1)}` : ''}${r.metadados.ajuste_singular ? ' · ajuste singular' : ''}`,
              ajuda: 'aic_bic',
            },
          ]}
        />
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Painel
          titulo="Observado × previsto"
          subtitulo={
            p && (
              <>
                {ROTULO_PREVISTO[filtros.previsto]}. {ROTULO_ESCALA(p.transformation)}
                {filtros.previsto === 'fora' && fora && ` ${fmtPct(fora.fracao_teste_sem_grupo_no_treino)} das previsões são de municípios sem o grupo no treino (só os efeitos fixos).`}
              </>
            )
          }
          altura="h-[520px]"
          regioes
          sobreposicao={overlay}
          tabela={
            r && (
              <TabelaSimples
                cabecalho={['Município', 'Grupo', 'Observado', 'Condicional', 'Marginal']}
                linhas={r.vetores_plot.observado_previsto.map(d => [d.unidade, d.grupo, fmt(d.observado, 2), fmt(d.previsto, 2), fmt(d.previsto_marginal, 2)])}
              />
            )
          }
        >
          {graficos && <Grafico opcao={graficos.yy} rotulo="Taxa observada contra a prevista pelo modelo multinível" />}
        </Painel>

        <div className="space-y-5">
          {r && componentes && (
            <Bloco titulo={<>Componentes de variância <Ajuda chave="icc" /></>}>
              <TabelaSimples
                cabecalho={['Termo', 'Variância', 'DP', ...componentes.termos.map(t => `corr. ${nomeFator(t)}`)]}
                linhas={[
                  ...linhasComponentes(componentes, nomeGrupo, nCorrelacoes),
                  ...(r.parametros.componentes_variancia_superior ? linhasComponentes(r.parametros.componentes_variancia_superior, 'Região', nCorrelacoes) : []),
                  ['Residual (σ²)', fmt(componentes.variancia_residual, 4), fmt(Math.sqrt(componentes.variancia_residual), 4), ...componentes.termos.map(() => '')],
                ]}
                rodape={`MixedModels.jl ${r.metadados.versoes.mixedmodels ?? ''} (Julia ${r.metadados.versoes.julia ?? ''}); otimizador: ${r.metadados.convergencia}, ${r.metadados.n_avaliacoes} avaliações.`}
              />
            </Bloco>
          )}
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <Bloco titulo="Pressupostos do nível 1 e dependência espacial">
          <TabelaTestes testes={testesNivel1} />
          {espacial && <NotaMoran k={espacial.pesos.k} distanciaMaxima={espacial.pesos.distancia_vizinho_km.maxima} permutacoes={espacial.y.n_permutacoes} />}
        </Bloco>
        <Bloco titulo={<>Normalidade dos efeitos de grupo <Ajuda chave="blup" /></>}>
          <TabelaTestes testes={testesBlups} />
          <p className="text-[11px] text-texto-3 mt-2">Com poucos grupos (27 UFs, 5 regiões), os testes têm pouco poder: não rejeitar não confirma a normalidade.</p>
        </Bloco>
      </div>

      {r && (
        <Bloco titulo={<>Efeitos fixos <Ajuda chave="ame" /> {(p?.transformation ?? 'nenhuma') !== 'nenhuma' && <Ajuda chave="replicacao_tcc" />}</>}>
          <TabelaCoeficientes parametros={r.parametros} nomeTermo={nomeFator} comTransformacao={(p?.transformation ?? 'nenhuma') !== 'nenhuma'} />
          <p className="text-[11px] text-texto-3 mt-2">
            AME no preditor marginal (o grupo típico, efeitos aleatórios em zero). Erros-padrão do GLS condicional às variâncias estimadas; p-valores pela aproximação normal.
          </p>
        </Bloco>
      )}

      {graficos && r && (
        <div className={`grid gap-5 ${graficos.blups.length + (graficos.blupsRegiao ? 1 : 0) > 1 ? 'xl:grid-cols-2' : ''}`}>
          {graficos.blups.map(b => (
            <Painel
              key={b.termo}
              titulo={`Efeito por ${nomeGrupo}: ${nomeFator(b.termo)}`}
              ajuda="blup"
              subtitulo="BLUP com IC 95% (variância condicional). Grupos com poucos municípios ficam perto de zero (encolhimento)."
              altura={nomeGrupo === 'UF' ? 'h-[520px]' : 'h-[260px]'}
              regioes={nomeGrupo === 'UF'}
              sobreposicao={overlay}
              tabela={tabelaEfeitos(r.efeitos_grupo, b.termo, nomeGrupo)}
            >
              <Grafico opcao={b.opcao} rotulo={`Efeitos aleatórios por ${nomeGrupo}, termo ${nomeFator(b.termo)}`} />
            </Painel>
          ))}
          {graficos.blupsRegiao && r.efeitos_grupo_superior && (
            <Painel
              titulo="Efeito por região (nível 3): intercepto"
              ajuda="blup"
              subtitulo="Desvio da região em relação à média; o efeito de cada UF (ao lado) é um desvio adicional em relação à sua região."
              altura="h-[520px]"
              sobreposicao={overlay}
              tabela={tabelaEfeitos(r.efeitos_grupo_superior, 'Intercepto', 'Região')}
            >
              <Grafico opcao={graficos.blupsRegiao} rotulo="Efeitos aleatórios por região, intercepto" />
            </Painel>
          )}
        </div>
      )}

      <div className="grid gap-5 xl:grid-cols-2">
        <Painel titulo="Resíduos condicionais × ajustados" ajuda="breusch_pagan" subtitulo="Escala do ajuste. Um funil indica heterocedasticidade." altura="h-[380px]" regioes sobreposicao={overlay}>
          {graficos && <Grafico opcao={graficos.residuos} rotulo="Resíduos condicionais contra valores ajustados" />}
        </Painel>
        <Painel titulo="Q-Q dos resíduos condicionais" ajuda="shapiro_francia" subtitulo="Pontos sobre a reta: resíduos compatíveis com a normal." altura="h-[380px]" sobreposicao={overlay}>
          {graficos && <Grafico opcao={graficos.qq} rotulo="Gráfico quantil-quantil dos resíduos condicionais" />}
        </Painel>
      </div>
    </div>
  );
}
