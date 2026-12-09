import { useMemo } from 'react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoObservadoPrevisto, opcaoQQ, opcaoResiduos } from '../../../../../shared/charts/opcoes';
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
import { fmt, fmtInteiro, fmtP } from '../../../../../shared/utils/formatadores';
import { useOLS } from '../../../api/consultas';
import { FATORES_PCA, nomeFator } from '../../../schemas/comum.schema';
import type { PayloadOLS } from '../../../schemas/modelos.schema';
import { OPCOES_TRANSFORMACAO, ROTULO_ESCALA } from '../esquema';
import type { PropsView } from './tipos';

export function ViewOLS({ contexto, filtros, definirFiltros }: PropsView) {
  const porRegiao = useCoresRegiao(e => e.ativo);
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
      yy: opcaoObservadoPrevisto(r.vetores_plot.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade, regiao: regiaoDoCodigo(d.cod_ibge) })), porRegiao),
      residuos: opcaoResiduos(r.vetores_plot.dispersao_residuos.map(d => ({ x: d.ajustado, y: d.residuo, rotulo: d.unidade, regiao: regiaoDoRotulo(d.unidade) })), porRegiao),
      qq: opcaoQQ(r.vetores_plot.qq_plot.map(d => ({ teorico: d.quantil_teorico, observado: d.residuo_observado }))),
    };
  }, [r, porRegiao]);

  const espacial = r?.diagnosticos.autocorrelacao_espacial;
  const testes: LinhaTeste[] = r
    ? [
        ...linhasNormalidade(r.diagnosticos.normalidade),
        linhaBreuschPagan(r.diagnosticos.heterocedasticidade),
        ...(espacial ? [linhaMoran('resíduos', espacial.residuos), linhaMoran('taxa observada', espacial.y)] : []),
      ]
    : [];
  const comTransformacao = (p?.transformation ?? 'nenhuma') !== 'nenhuma';
  const overlay = consulta.isFetching ? <OverlayCarregandoPainel /> : undefined;

  return (
    <div className="space-y-5">
      <BarraFiltros
        avancado={
          <>
            <Seletor
              rotulo="Erros-padrão"
              valor={filtros.cov}
              largura="w-56"
              opcoes={[
                { valor: 'HC3', rotulo: 'Robustos (HC3)' },
                { valor: 'HC2', rotulo: 'Robustos (HC2)' },
                { valor: 'HC1', rotulo: 'Robustos (HC1)' },
                { valor: 'HC0', rotulo: 'Robustos (HC0)' },
                { valor: 'nonrobust', rotulo: 'Clássicos' },
              ] as const}
              aoMudar={v => definirFiltros({ cov: v })}
            />
            <Seletor rotulo="Teste de normalidade" valor={filtros.testeNorm} largura="w-56" opcoes={[{ valor: 'shapiro-francia', rotulo: 'Shapiro-Francia (TCC)' }, { valor: 'shapiro-wilk', rotulo: 'Shapiro-Wilk' }] as const} aoMudar={v => definirFiltros({ testeNorm: v })} />
            <Seletor rotulo="Vizinhos no I de Moran" valor={filtros.k} largura="w-28" opcoes={[4, 5, 6, 8, 10].map(k => ({ valor: k, rotulo: String(k) }))} aoMudar={v => definirFiltros({ k: v })} />
          </>
        }
      >
        <Seletor rotulo="Transformação de y" valor={filtros.transf} largura="w-36" opcoes={OPCOES_TRANSFORMACAO} aoMudar={v => definirFiltros({ transf: v })} />
        <CaixasSelecao rotulo="Fatores" valores={filtros.fatores} opcoes={FATORES_PCA.map(f => ({ valor: f, rotulo: nomeFator(f) }))} aoMudar={v => definirFiltros({ fatores: v })} minimo={1} />
        {r && <BotaoRessalvas ressalvas={r.ressalvas} />}
      </BarraFiltros>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao ajustar a regressão.')} />}

      {r && (
        <GradeKpi
          colunas="lg:grid-cols-6"
          itens={[
            { rotulo: 'R² (escala do ajuste)', valor: fmt(r.qualidade_ajuste.r_quadrado, 3), nota: `ajustado ${fmt(r.qualidade_ajuste.r_quadrado_ajustado, 3)}`, ajuda: 'r2' },
            { rotulo: 'R² na escala da taxa', valor: fmt(r.qualidade_ajuste.escala_taxa.r_quadrado, 3), nota: `corr² ${fmt(r.qualidade_ajuste.escala_taxa.corr_quadrado, 3)}`, ajuda: 'r2', destaque: true },
            { rotulo: 'RMSE (taxa)', valor: fmt(r.qualidade_ajuste.escala_taxa.rmse, 2), nota: `MAE ${fmt(r.qualidade_ajuste.escala_taxa.mae, 2)}`, ajuda: 'rmse' },
            { rotulo: 'F', valor: fmt(r.qualidade_ajuste.f_estatistica, 2), nota: `p ${fmtP(r.qualidade_ajuste.f_p_valor)}` },
            { rotulo: 'AIC', valor: fmt(r.qualidade_ajuste.aic, 1), nota: `BIC ${fmt(r.qualidade_ajuste.bic, 1)}`, ajuda: 'aic_bic' },
            { rotulo: 'n · λ da Box-Cox', valor: fmtInteiro(r.metadados.n_observacoes), nota: r.metadados.lambda_boxcox !== null ? `λ = ${fmt(r.metadados.lambda_boxcox, 4)}` : 'sem Box-Cox', ajuda: 'lambda_boxcox' },
          ]}
        />
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Painel
          titulo="Observado × previsto"
          subtitulo={p && `${ROTULO_ESCALA(p.transformation)} Dentro da amostra (${r?.metadados.ajuste_pca}, ${p.ano_referencia}). Reta: previsão perfeita.`}
          altura="h-[520px]"
          regioes
          sobreposicao={overlay}
          tabela={r && <TabelaSimples cabecalho={['Município', 'Observado', 'Previsto']} linhas={r.vetores_plot.observado_previsto.map(d => [d.unidade, fmt(d.observado, 2), fmt(d.previsto, 2)])} />}
        >
          {graficos && <Grafico opcao={graficos.yy} rotulo="Taxa observada contra a prevista pela regressão linear" />}
        </Painel>

        <div className="space-y-5">
          <Bloco titulo="Pressupostos (resíduos na escala do ajuste)">
            <TabelaTestes testes={testes} />
            {espacial && <NotaMoran k={espacial.pesos.k} distanciaMaxima={espacial.pesos.distancia_vizinho_km.maxima} permutacoes={espacial.y.n_permutacoes} />}
          </Bloco>
          {r && (
            <Bloco titulo={<>Multicolinearidade <Ajuda chave="vif" /></>}>
              <TabelaSimples cabecalho={['Termo', 'VIF']} linhas={Object.entries(r.diagnosticos.vif).map(([t, v]) => [nomeFator(t), fmt(v, 2)])} />
            </Bloco>
          )}
        </div>
      </div>

      {r && (
        <Bloco titulo={<>Coeficientes (erros-padrão {r.metadados.covariancia_tipo === 'nonrobust' ? 'clássicos' : r.metadados.covariancia_tipo}) <Ajuda chave="ame" /> {comTransformacao && <Ajuda chave="replicacao_tcc" />}</>}>
          <TabelaCoeficientes parametros={r.parametros} nomeTermo={nomeFator} comTransformacao={comTransformacao} />
        </Bloco>
      )}

      <div className="grid gap-5 xl:grid-cols-2">
        <Painel titulo="Resíduos × ajustados" ajuda="breusch_pagan" subtitulo="Escala do ajuste. Um funil indica heterocedasticidade." altura="h-[380px]" regioes sobreposicao={overlay}>
          {graficos && <Grafico opcao={graficos.residuos} rotulo="Resíduos contra valores ajustados" />}
        </Painel>
        <Painel titulo="Q-Q dos resíduos" ajuda="shapiro_francia" subtitulo="Pontos sobre a reta: resíduos compatíveis com a normal." altura="h-[380px]" sobreposicao={overlay}>
          {graficos && <Grafico opcao={graficos.qq} rotulo="Gráfico quantil-quantil dos resíduos" />}
        </Painel>
      </div>
    </div>
  );
}
