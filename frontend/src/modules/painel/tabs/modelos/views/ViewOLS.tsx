import { useMemo } from 'react';
import { Activity, ScatterChart, Sigma } from 'lucide-react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoObservadoPrevisto, opcaoQQ, opcaoResiduos } from '../../../../../shared/charts/opcoes';
import { PainelGrafico } from '../../../../../shared/components/cards/PainelGrafico';
import { CaixasSelecao, LinhaControles, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { NotaMoran, TabelaCoeficientes } from '../../../../../shared/components/estatistica/Resultados';
import { linhaMoran, linhasNormalidade } from '../../../../../shared/components/estatistica/testes';
import { Bloco, GradeMetricas, ListaRessalvas, TabelaSimples, TabelaTestes, type LinhaTeste } from '../../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro, fmtP } from '../../../../../shared/utils/formatadores';
import { useOLS } from '../../../api/consultas';
import { FATORES_PCA, nomeFator } from '../../../schemas/comum.schema';
import type { PayloadOLS } from '../../../schemas/modelos.schema';
import { OPCOES_TRANSFORMACAO, ROTULO_ESCALA } from '../esquema';
import type { PropsView } from './tipos';

export function ViewOLS({ contexto, filtros, definirFiltros }: PropsView) {
  const payload: PayloadOLS = {
    ano_referencia: contexto.ano,
    features_x: [...filtros.fatores],
    transformation: filtros.transf,
    cov_type: filtros.cov,
    test_norm: filtros.testeNorm,
    ajuste_pca: contexto.ajuste,
    k_vizinhos: filtros.k,
  };
  const consulta = useOLS(payload, contexto.ajuste !== null);
  const r = consulta.data?.dados;
  const p = consulta.data?.parametros;

  const graficos = useMemo(() => {
    if (!r) return null;
    return {
      yy: opcaoObservadoPrevisto(r.vetores_plot.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade }))),
      residuos: opcaoResiduos(r.vetores_plot.dispersao_residuos.map(d => ({ x: d.ajustado, y: d.residuo, rotulo: d.unidade }))),
      qq: opcaoQQ(r.vetores_plot.qq_plot.map(d => ({ teorico: d.quantil_teorico, observado: d.residuo_observado }))),
    };
  }, [r]);

  const testes: LinhaTeste[] = r
    ? [
        ...linhasNormalidade(r.diagnosticos.normalidade),
        { nome: r.diagnosticos.heterocedasticidade.teste, hipoteseNula: 'variância constante', estatistica: r.diagnosticos.heterocedasticidade.estatistica, p: r.diagnosticos.heterocedasticidade.p_valor },
        ...(r.diagnosticos.autocorrelacao_espacial
          ? [linhaMoran('resíduos', r.diagnosticos.autocorrelacao_espacial.residuos), linhaMoran('taxa observada', r.diagnosticos.autocorrelacao_espacial.y)]
          : []),
      ]
    : [];
  const comTransformacao = (p?.transformation ?? 'nenhuma') !== 'nenhuma';
  const sobreposicao = consulta.isFetching && <OverlayCarregandoPainel classeSpinner="text-amber-400" />;

  return (
    <div className="space-y-6">
      <LinhaControles>
        <Seletor rotulo="Transformação de y" valor={filtros.transf} largura="w-36" opcoes={OPCOES_TRANSFORMACAO} aoMudar={v => definirFiltros({ transf: v })} />
        <Seletor
          rotulo="Erros-padrão"
          valor={filtros.cov}
          largura="w-36"
          opcoes={[
            { valor: 'HC3', rotulo: 'Robustos (HC3)' },
            { valor: 'HC2', rotulo: 'Robustos (HC2)' },
            { valor: 'HC1', rotulo: 'Robustos (HC1)' },
            { valor: 'HC0', rotulo: 'Robustos (HC0)' },
            { valor: 'nonrobust', rotulo: 'Clássicos' },
          ] as const}
          aoMudar={v => definirFiltros({ cov: v })}
        />
        <Seletor rotulo="Normalidade" valor={filtros.testeNorm} largura="w-36" opcoes={[{ valor: 'shapiro-francia', rotulo: 'Shapiro-Francia' }, { valor: 'shapiro-wilk', rotulo: 'Shapiro-Wilk' }] as const} aoMudar={v => definirFiltros({ testeNorm: v })} />
        <Seletor rotulo="Vizinhos (Moran)" valor={filtros.k} largura="w-28" opcoes={[4, 5, 6, 8, 10].map(k => ({ valor: k, rotulo: String(k) }))} aoMudar={v => definirFiltros({ k: v })} />
        <CaixasSelecao rotulo="Fatores" valores={filtros.fatores} opcoes={FATORES_PCA.map(f => ({ valor: f, rotulo: nomeFator(f) }))} aoMudar={v => definirFiltros({ fatores: v })} minimo={1} />
      </LinhaControles>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao ajustar a regressão.')} />}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <PainelGrafico
          Icone={ScatterChart}
          classeIcone="text-amber-400"
          titulo="Observado × previsto"
          subtitulo={p && `${ROTULO_ESCALA(p.transformation)} Dentro da amostra (${r?.metadados.ajuste_pca}, ${p.ano_referencia}). Reta: previsão perfeita.`}
          altura="480px"
          sobreposicao={sobreposicao}
          tabela={r && <TabelaSimples cabecalho={['Município', 'Observado', 'Previsto']} linhas={r.vetores_plot.observado_previsto.map(d => [d.unidade, fmt(d.observado, 2), fmt(d.previsto, 2)])} />}
        >
          {graficos && <Grafico opcao={graficos.yy} rotulo="Taxa observada contra a prevista pela regressão linear" />}
        </PainelGrafico>

        <div className="space-y-4">
          {r && (
            <GradeMetricas
              itens={[
                { rotulo: 'R² (escala do ajuste)', valor: fmt(r.qualidade_ajuste.r_quadrado, 3), nota: `ajustado ${fmt(r.qualidade_ajuste.r_quadrado_ajustado, 3)}` },
                { rotulo: 'R² na escala da taxa', valor: fmt(r.qualidade_ajuste.escala_taxa.r_quadrado, 3), nota: `corr² ${fmt(r.qualidade_ajuste.escala_taxa.corr_quadrado, 3)}` },
                { rotulo: 'RMSE (taxa)', valor: fmt(r.qualidade_ajuste.escala_taxa.rmse, 2), nota: `MAE ${fmt(r.qualidade_ajuste.escala_taxa.mae, 2)}` },
                { rotulo: 'F', valor: fmt(r.qualidade_ajuste.f_estatistica, 2), nota: `p ${fmtP(r.qualidade_ajuste.f_p_valor)}` },
                { rotulo: 'AIC / BIC', valor: `${fmt(r.qualidade_ajuste.aic, 1)}`, nota: `BIC ${fmt(r.qualidade_ajuste.bic, 1)}` },
                { rotulo: 'n / λ Box-Cox', valor: fmtInteiro(r.metadados.n_observacoes), nota: r.metadados.lambda_boxcox !== null ? `λ = ${fmt(r.metadados.lambda_boxcox, 4)}` : 'sem Box-Cox' },
              ]}
            />
          )}
          <Bloco titulo="Pressupostos (resíduos na escala do ajuste)">
            <TabelaTestes testes={testes} />
            {r?.diagnosticos.autocorrelacao_espacial && (
              <NotaMoran k={r.diagnosticos.autocorrelacao_espacial.pesos.k} distanciaMaxima={r.diagnosticos.autocorrelacao_espacial.pesos.distancia_vizinho_km.maxima} permutacoes={r.diagnosticos.autocorrelacao_espacial.y.n_permutacoes} />
            )}
          </Bloco>
          {r && (
            <Bloco titulo="Multicolinearidade (VIF)">
              <TabelaSimples cabecalho={['Termo', 'VIF']} linhas={Object.entries(r.diagnosticos.vif).map(([t, v]) => [nomeFator(t), fmt(v, 2)])} />
            </Bloco>
          )}
        </div>
      </div>

      {r && (
        <Bloco titulo={`Coeficientes (erros-padrão ${r.metadados.covariancia_tipo === 'nonrobust' ? 'clássicos' : r.metadados.covariancia_tipo})`}>
          <TabelaCoeficientes parametros={r.parametros} nomeTermo={nomeFator} comTransformacao={comTransformacao} />
        </Bloco>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <PainelGrafico Icone={Activity} classeIcone="text-amber-400" titulo="Resíduos × ajustados" subtitulo="Escala do ajuste. Um funil indica heterocedasticidade." altura="360px" sobreposicao={sobreposicao}>
          {graficos && <Grafico opcao={graficos.residuos} rotulo="Resíduos contra valores ajustados" />}
        </PainelGrafico>
        <PainelGrafico Icone={Sigma} classeIcone="text-amber-400" titulo="Q-Q dos resíduos" subtitulo="Pontos sobre a reta: resíduos compatíveis com a normal." altura="360px" sobreposicao={sobreposicao}>
          {graficos && <Grafico opcao={graficos.qq} rotulo="Gráfico quantil-quantil dos resíduos" />}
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
