import { useMemo } from 'react';
import { Activity, ListOrdered, ScatterChart, Sigma } from 'lucide-react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoIntervalos, opcaoObservadoPrevisto, opcaoQQ, opcaoResiduos } from '../../../../../shared/charts/opcoes';
import { PainelGrafico } from '../../../../../shared/components/cards/PainelGrafico';
import { LinhaControles, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { NotaMoran, TabelaCoeficientes } from '../../../../../shared/components/estatistica/Resultados';
import { linhaMoran, linhasNormalidade } from '../../../../../shared/components/estatistica/testes';
import { Bloco, GradeMetricas, ListaRessalvas, TabelaSimples, TabelaTestes, type LinhaTeste } from '../../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro, fmtPct } from '../../../../../shared/utils/formatadores';
import { useMultinivel } from '../../../api/consultas';
import { FATORES_PCA, nomeFator } from '../../../schemas/comum.schema';
import type { PayloadMultinivel } from '../../../schemas/modelos.schema';
import { OPCOES_TRANSFORMACAO, ROTULO_ESCALA } from '../esquema';
import type { PropsView } from './tipos';

const ROTULO_PREVISTO = {
  condicional: 'Condicional (com o efeito da UF), dentro da amostra',
  marginal: 'Marginal (só os fatores), dentro da amostra',
  fora: 'Fora da amostra (validação cruzada 5×3)',
} as const;

export function ViewMultinivel({ contexto, filtros, definirFiltros }: PropsView) {
  const payload: PayloadMultinivel = {
    ano_referencia: contexto.ano,
    features_x: [...FATORES_PCA],
    efeitos_aleatorios: filtros.inclinacao === 'nenhuma' ? [] : [filtros.inclinacao],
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
  const nomeGrupo = p?.grupo === 'regiao' ? 'região' : 'UF';

  const graficos = useMemo(() => {
    if (!r) return null;
    const pontos =
      filtros.previsto === 'fora' && r.fora_amostra
        ? r.fora_amostra.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade }))
        : r.vetores_plot.observado_previsto.map(d => ({
            x: filtros.previsto === 'marginal' ? d.previsto_marginal : d.previsto,
            y: d.observado,
            rotulo: `${d.unidade} (${d.grupo})`,
          }));
    const termos = r.metadados.efeitos_aleatorios;
    return {
      yy: opcaoObservadoPrevisto(pontos),
      residuos: opcaoResiduos(r.vetores_plot.dispersao_residuos.map(d => ({ x: d.ajustado, y: d.residuo, rotulo: d.unidade }))),
      qq: opcaoQQ(r.vetores_plot.qq_plot.map(d => ({ teorico: d.quantil_teorico, observado: d.residuo_observado }))),
      blups: termos.map(termo => ({
        termo,
        opcao: opcaoIntervalos(
          r.efeitos_grupo.map(g => ({
            rotulo: g.grupo,
            estimativa: g.efeitos[termo].blup,
            inferior: g.efeitos[termo].ic_95[0],
            superior: g.efeitos[termo].ic_95[1],
            detalhe: `${g.n_municipios} município(s)`,
          })),
          termo === 'Intercepto' ? 'Desvio do intercepto (escala do ajuste)' : `Desvio da inclinação de ${nomeFator(termo)}`,
        ),
      })),
    };
  }, [r, filtros.previsto]);

  const testes: LinhaTeste[] = r
    ? [
        ...linhasNormalidade(r.diagnosticos.normalidade_nivel1, ' (nível 1)'),
        { nome: 'Breusch-Pagan', hipoteseNula: 'variância constante', estatistica: r.diagnosticos.heterocedasticidade.estatistica, p: r.diagnosticos.heterocedasticidade.p_valor },
        ...Object.entries(r.diagnosticos.normalidade_nivel2).flatMap(([termo, ts]) =>
          linhasNormalidade(ts, ` (BLUPs: ${nomeFator(termo)})`, `efeitos de ${nomeGrupo} normais`),
        ),
        ...(r.diagnosticos.autocorrelacao_espacial
          ? [
              linhaMoran('resíduos condicionais', r.diagnosticos.autocorrelacao_espacial.residuos),
              linhaMoran('resíduos marginais', r.diagnosticos.autocorrelacao_espacial.residuos_marginais),
              linhaMoran('taxa observada', r.diagnosticos.autocorrelacao_espacial.y),
            ]
          : []),
      ]
    : [];

  const q = r?.qualidade_ajuste;
  const fora = r?.fora_amostra;
  const sobreposicao = consulta.isFetching && <OverlayCarregandoPainel classeSpinner="text-amber-400" />;

  return (
    <div className="space-y-6">
      <LinhaControles>
        <Seletor
          rotulo="Inclinação aleatória"
          valor={filtros.inclinacao}
          largura="w-44"
          opcoes={[{ valor: 'fator_emprego' as const, rotulo: 'Emprego (TCC)' }, { valor: 'nenhuma' as const, rotulo: 'Nenhuma (só intercepto)' }, ...FATORES_PCA.filter(f => f !== 'fator_emprego').map(f => ({ valor: f, rotulo: nomeFator(f) }))]}
          aoMudar={v => definirFiltros({ inclinacao: v })}
        />
        <Seletor rotulo="Grupo (nível 2)" valor={filtros.grupo} largura="w-28" opcoes={[{ valor: 'uf', rotulo: 'UF' }, { valor: 'regiao', rotulo: 'Região' }] as const} aoMudar={v => definirFiltros({ grupo: v })} />
        <Seletor rotulo="Transformação de y" valor={filtros.transf} largura="w-36" opcoes={OPCOES_TRANSFORMACAO} aoMudar={v => definirFiltros({ transf: v })} />
        <Seletor rotulo="Estimação" valor={filtros.reml ? 'reml' : 'ml'} largura="w-28" opcoes={[{ valor: 'reml', rotulo: 'REML' }, { valor: 'ml', rotulo: 'ML' }] as const} aoMudar={v => definirFiltros({ reml: v === 'reml' })} />
        <Seletor rotulo="Vizinhos (Moran)" valor={filtros.k} largura="w-28" opcoes={[4, 5, 6, 8, 10].map(k => ({ valor: k, rotulo: String(k) }))} aoMudar={v => definirFiltros({ k: v })} />
      </LinhaControles>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao ajustar o modelo multinível.')} />}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <PainelGrafico
          Icone={ScatterChart}
          classeIcone="text-amber-400"
          titulo="Observado × previsto"
          subtitulo={p && `${ROTULO_PREVISTO[filtros.previsto]}. ${ROTULO_ESCALA(p.transformation)}`}
          altura="480px"
          sobreposicao={sobreposicao}
          tabela={
            r && (
              <TabelaSimples
                cabecalho={['Município', nomeGrupo, 'Observado', 'Condicional', 'Marginal']}
                linhas={r.vetores_plot.observado_previsto.map(d => [d.unidade, d.grupo, fmt(d.observado, 2), fmt(d.previsto, 2), fmt(d.previsto_marginal, 2)])}
              />
            )
          }
        >
          {graficos && <Grafico opcao={graficos.yy} rotulo="Taxa observada contra a prevista pelo modelo multinível" />}
        </PainelGrafico>

        <div className="space-y-4">
          <Seletor
            rotulo="Previsão no gráfico"
            valor={filtros.previsto}
            largura="w-72"
            opcoes={(['condicional', 'marginal', 'fora'] as const).map(v => ({ valor: v, rotulo: ROTULO_PREVISTO[v] }))}
            aoMudar={v => definirFiltros({ previsto: v })}
          />
          {r && q && (
            <GradeMetricas
              itens={[
                { rotulo: 'ICC (modelo nulo)', valor: fmtPct(q.icc.nulo.icc), nota: `${fmt(q.icc.nulo.tau00, 3)} de ${fmt(q.icc.nulo.total, 3)}` },
                { rotulo: 'ICC (modelo final)', valor: fmtPct(q.icc.final.icc), nota: `${fmt(q.icc.final.tau00, 3)} de ${fmt(q.icc.final.total, 3)}` },
                { rotulo: 'R² de Nakagawa', valor: `${fmt(q.r2_nakagawa.marginal, 3)} / ${fmt(q.r2_nakagawa.condicional, 3)}`, nota: 'marginal / condicional' },
                { rotulo: 'Pseudo-R² do TCC', valor: fmt(q.escala_taxa.condicional.corr_quadrado, 3), nota: 'corr² com ŷ condicional' },
                { rotulo: 'R² fora (condicional)', valor: fora ? fmt(fora.condicional.folds.r_quadrado.media, 3) : '-', nota: fora ? `± ${fmt(fora.condicional.folds.r_quadrado.dp, 3)} nos ${fora.particoes.n_folds * fora.particoes.n_repeticoes} folds` : undefined },
                { rotulo: 'R² fora (só fatores)', valor: fora ? fmt(fora.marginal.folds.r_quadrado.media, 3) : '-', nota: fora ? `± ${fmt(fora.marginal.folds.r_quadrado.dp, 3)}` : undefined },
                { rotulo: 'RMSE dentro / fora', valor: `${fmt(q.escala_taxa.condicional.rmse, 1)} / ${fora ? fmt(fora.condicional.folds.rmse.media, 1) : '-'}`, nota: 'escala da taxa, condicional' },
                { rotulo: `n / ${nomeGrupo}s`, valor: `${fmtInteiro(r.metadados.n_observacoes)} / ${r.metadados.n_grupos}`, nota: `${r.metadados.tamanho_grupos.minimo} a ${r.metadados.tamanho_grupos.maximo} por grupo` },
                { rotulo: q.criterio === 'ML' ? 'AIC / BIC' : 'Log-verossimilhança', valor: q.criterio === 'ML' ? `${fmt(q.aic, 1)} / ${fmt(q.bic, 1)}` : fmt(q.log_verossimilhanca, 2), nota: `${q.criterio}${r.metadados.ajuste_singular ? ' · ajuste singular' : ''}` },
              ]}
            />
          )}
          {fora && (
            <p className="text-[11px] text-slate-500">
              Fora da amostra, {fmtPct(fora.fracao_teste_sem_grupo_no_treino)} das previsões são de municípios cuja {nomeGrupo} não estava no treino; eles
              recebem só os efeitos fixos. Os escores da PCA são os do ajuste escolhido (calculados na amostra inteira).
            </p>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Bloco titulo="Pressupostos e diagnósticos">
          <TabelaTestes testes={testes} />
          {r?.diagnosticos.autocorrelacao_espacial && (
            <NotaMoran k={r.diagnosticos.autocorrelacao_espacial.pesos.k} distanciaMaxima={r.diagnosticos.autocorrelacao_espacial.pesos.distancia_vizinho_km.maxima} permutacoes={r.diagnosticos.autocorrelacao_espacial.y.n_permutacoes} />
          )}
        </Bloco>
        {r && (
          <Bloco titulo="Componentes de variância">
            <TabelaSimples
              cabecalho={['Termo', 'Variância', 'Desvio-padrão', ...r.parametros.componentes_variancia.termos.map(t => `corr. ${nomeFator(t)}`)]}
              linhas={[
                ...r.parametros.componentes_variancia.termos.map((t, i) => [
                  `${nomeGrupo}: ${nomeFator(t)}`,
                  fmt(r.parametros.componentes_variancia.covariancia[i][i], 4),
                  fmt(r.parametros.componentes_variancia.desvios_padrao[i], 4),
                  ...r.parametros.componentes_variancia.correlacoes[i].map(c => fmt(c, 3)),
                ]),
                ['Residual (σ²)', fmt(r.parametros.componentes_variancia.variancia_residual, 4), fmt(Math.sqrt(r.parametros.componentes_variancia.variancia_residual), 4), ...r.parametros.componentes_variancia.termos.map(() => '')],
              ]}
              rodape={`MixedModels.jl ${r.metadados.versoes.mixedmodels ?? ''} (Julia ${r.metadados.versoes.julia ?? ''}); otimizador: ${r.metadados.convergencia}.`}
            />
          </Bloco>
        )}
      </div>

      {r && (
        <Bloco titulo="Efeitos fixos">
          <TabelaCoeficientes parametros={r.parametros} nomeTermo={nomeFator} comTransformacao={(p?.transformation ?? 'nenhuma') !== 'nenhuma'} />
          <p className="text-[11px] text-slate-500 mt-2">AME calculado no preditor marginal (a {nomeGrupo} típica, efeito aleatório zero). Erros-padrão do GLS condicional às variâncias estimadas; p-valores pela aproximação normal.</p>
        </Bloco>
      )}

      <div className={`grid gap-6 ${graficos && graficos.blups.length > 1 ? 'lg:grid-cols-2' : ''}`}>
        {graficos?.blups.map(b => (
          <PainelGrafico
            key={b.termo}
            Icone={ListOrdered}
            classeIcone="text-amber-400"
            titulo={`Efeito por ${nomeGrupo}: ${nomeFator(b.termo)}`}
            subtitulo="BLUP com IC 95% (variância condicional). Grupos com poucos municípios ficam perto de zero (encolhimento)."
            altura="480px"
            sobreposicao={sobreposicao}
            tabela={
              r && (
                <TabelaSimples
                  cabecalho={[nomeGrupo, 'Municípios', 'BLUP', 'IC 95%']}
                  linhas={r.efeitos_grupo.map(g => [g.grupo, g.n_municipios, fmt(g.efeitos[b.termo].blup, 3), `[${fmt(g.efeitos[b.termo].ic_95[0], 3)}; ${fmt(g.efeitos[b.termo].ic_95[1], 3)}]`])}
                />
              )
            }
          >
            <Grafico opcao={b.opcao} rotulo={`Efeitos aleatórios por ${nomeGrupo}, termo ${nomeFator(b.termo)}`} />
          </PainelGrafico>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <PainelGrafico Icone={Activity} classeIcone="text-amber-400" titulo="Resíduos condicionais × ajustados" subtitulo="Escala do ajuste." altura="360px" sobreposicao={sobreposicao}>
          {graficos && <Grafico opcao={graficos.residuos} rotulo="Resíduos condicionais contra valores ajustados" />}
        </PainelGrafico>
        <PainelGrafico Icone={Sigma} classeIcone="text-amber-400" titulo="Q-Q dos resíduos condicionais" altura="360px" sobreposicao={sobreposicao}>
          {graficos && <Grafico opcao={graficos.qq} rotulo="Gráfico quantil-quantil dos resíduos condicionais" />}
        </PainelGrafico>
      </div>

      {r && (
        <Bloco titulo="Ressalvas">
          <ListaRessalvas ressalvas={r.ressalvas} />
        </Bloco>
      )}
    </div>
  );
}
