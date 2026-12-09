import { useMemo } from 'react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoObservadoPrevisto } from '../../../../../shared/charts/opcoes';
import { BarraFiltros, CaixasSelecao, Interruptor, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { BotaoDetalhe, BotaoRessalvas } from '../../../../../shared/components/estatistica/Ressalvas';
import { TabelaCoeficientes } from '../../../../../shared/components/estatistica/Resultados';
import { Bloco, TabelaSimples, TabelaTestes } from '../../../../../shared/components/estatistica/Tabelas';
import { linhaBreuschPagan, linhasNormalidade } from '../../../../../shared/components/estatistica/testes';
import { Ajuda } from '../../../../../shared/components/ui/Ajuda';
import { GradeKpi } from '../../../../../shared/components/ui/Kpi';
import { Painel } from '../../../../../shared/components/ui/Painel';
import { regiaoDoCodigo, useCoresRegiao } from '../../../../../shared/regioes';
import { fmt, fmtInteiro } from '../../../../../shared/utils/formatadores';
import { useIndicadores, useSelecao } from '../../../api/consultas';
import type { PayloadSelecao } from '../../../schemas/modelos.schema';
import { INDICADORES_DO_DESFECHO, OPCOES_TRANSFORMACAO, ROTULO_ESCALA, VARIAVEIS_PCA_TCC } from '../esquema';
import type { PropsView } from './tipos';

const POP_MINIMA = 100_000;
const NOME_METODO = { exaustivo: 'Busca exaustiva', forward: 'Forward', backward: 'Backward', substituicao: 'Substituição' } as const;
const NOME_CRITERIO = { rmse_cv: 'RMSE fora da amostra', aic: 'AIC', bic: 'BIC', r2_ajustado: 'R² ajustado' } as const;
const NOME_ACAO = { entra: 'entra', sai: 'sai', sai_vif: 'sai (VIF)', troca: 'troca' } as const;

export function ViewSelecao({ contexto, filtros, definirFiltros }: PropsView) {
  const porRegiao = useCoresRegiao(e => e.ativo);
  const indicadores = useIndicadores();
  const nome = (cod: string) => indicadores.data?.find(i => i.cod_indicador === cod)?.nome_indicador ?? cod;
  const personalizadas = filtros.candidatas.length > 0;
  const payload: PayloadSelecao = {
    ano_referencia: contexto.ano,
    pop_minima: POP_MINIMA,
    ...(personalizadas ? { candidatas: [...filtros.candidatas] } : {}),
    n_variaveis: filtros.nVariaveis,
    vif_maximo: Number(filtros.vifMaximo),
    metodo: filtros.metodo,
    criterio: filtros.criterio,
    transformation: filtros.transfSelecao,
    top: 10,
    avaliacao_aninhada: filtros.aninhada,
  };
  const consulta = useSelecao(payload, true);
  const r = consulta.data?.dados;
  const melhor = r?.ranking[0];
  const ols = r?.ols_melhor;
  const yy = useMemo(
    () => (ols ? opcaoObservadoPrevisto(ols.vetores_plot.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade, regiao: regiaoDoCodigo(d.cod_ibge) })), porRegiao) : null),
    [ols, porRegiao],
  );
  const candidatasPossiveis = (indicadores.data ?? []).filter(i => !INDICADORES_DO_DESFECHO.has(i.cod_indicador));
  const overlay = consulta.isFetching ? <OverlayCarregandoPainel /> : undefined;

  return (
    <div className="space-y-5">
      <BarraFiltros
        avancado={
          <>
            <Seletor rotulo="VIF máximo da combinação" valor={filtros.vifMaximo} largura="w-28" opcoes={(['5', '10', '20'] as const).map(v => ({ valor: v, rotulo: v }))} aoMudar={v => definirFiltros({ vifMaximo: v })} />
            <Interruptor rotulo="Avaliação aninhada (refaz a seleção em cada fold externo; mais lenta)" ligado={filtros.aninhada} aoMudar={v => definirFiltros({ aninhada: v })} />
          </>
        }
      >
        <Seletor rotulo="Variáveis" valor={filtros.nVariaveis} largura="w-24" opcoes={Array.from({ length: 10 }, (_, i) => ({ valor: i + 1, rotulo: String(i + 1) }))} aoMudar={v => definirFiltros({ nVariaveis: v })} />
        <Seletor rotulo="Método" valor={filtros.metodo} largura="w-36" opcoes={(Object.keys(NOME_METODO) as (keyof typeof NOME_METODO)[]).map(m => ({ valor: m, rotulo: NOME_METODO[m] }))} aoMudar={v => definirFiltros({ metodo: v })} />
        <Seletor rotulo="Critério" valor={filtros.criterio} largura="w-44" opcoes={(Object.keys(NOME_CRITERIO) as (keyof typeof NOME_CRITERIO)[]).map(c => ({ valor: c, rotulo: NOME_CRITERIO[c] }))} aoMudar={v => definirFiltros({ criterio: v })} />
        <Seletor rotulo="Transformação de y" valor={filtros.transfSelecao} largura="w-36" opcoes={OPCOES_TRANSFORMACAO} aoMudar={v => definirFiltros({ transfSelecao: v })} />
        <div className="flex items-end gap-2">
          <BotaoDetalhe rotulo={personalizadas ? `Candidatas (${filtros.candidatas.length})` : 'Candidatas (18 da PCA)'} titulo="Variáveis candidatas" largura="max-w-6xl">
            <CaixasSelecao
              rotulo="Indicadores do ano (o desfecho e as contagens de homicídio ficam de fora). Sem mudança, valem as 18 variáveis da PCA do TCC."
              valores={personalizadas ? filtros.candidatas : VARIAVEIS_PCA_TCC}
              opcoes={candidatasPossiveis.map(i => ({ valor: i.cod_indicador, rotulo: i.nome_indicador }))}
              colunas="grid-3"
              aoMudar={v => {
                const igualAoPadrao = v.length === VARIAVEIS_PCA_TCC.length && VARIAVEIS_PCA_TCC.every(c => v.includes(c));
                definirFiltros({ candidatas: igualAoPadrao ? null : v });
              }}
              minimo={2}
            />
          </BotaoDetalhe>
          {r && r.caminho.length > 0 && (
            <BotaoDetalhe rotulo="Caminho" titulo={`Caminho do ${NOME_METODO[r.metodo as keyof typeof NOME_METODO] ?? r.metodo}`}>
              <TabelaSimples
                colunasTexto={[1, 2]}
                cabecalho={['Passo', 'Ação', 'Variável', 'Critério', 'VIF']}
                linhas={r.caminho.map((p, i) => [i + 1, NOME_ACAO[p.acao], p.acao === 'troca' ? `${nome(p.sai ?? '')} → ${nome(p.entra ?? '')}` : nome(p.variavel ?? ''), fmt(p.criterio, 3), fmt(p.vif, 2)])}
              />
            </BotaoDetalhe>
          )}
          {r?.aninhada && (
            <BotaoDetalhe rotulo="Folds da aninhada" titulo="Avaliação aninhada: a seleção refeita no treino de cada fold externo">
              <TabelaSimples
                colunasTexto={[1]}
                cabecalho={['Fold', 'Variáveis escolhidas', 'RMSE', 'R²']}
                linhas={r.aninhada.por_fold.map((f, i) => [i + 1, <span className="whitespace-normal">{f.variaveis.map(nome).join(' · ')}</span>, fmt(f.rmse, 2), fmt(f.r_quadrado, 3)])}
              />
            </BotaoDetalhe>
          )}
          {r && <BotaoRessalvas ressalvas={r.ressalvas} />}
        </div>
      </BarraFiltros>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha na seleção de variáveis.')} />}

      {r && melhor && (
        <GradeKpi
          colunas="lg:grid-cols-6"
          itens={[
            { rotulo: 'Melhor combinação', valor: `${melhor.variaveis.length} variáveis`, nota: `VIF máximo ${fmt(melhor.vif_max, 2)}`, ajuda: 'vif' },
            { rotulo: 'R² fora (critério)', valor: fmt(melhor.r_quadrado_cv, 3), nota: `RMSE ${fmt(melhor.rmse_cv, 2)} ± ${fmt(melhor.rmse_cv_dp, 2)}`, ajuda: 'r2_fora' },
            {
              rotulo: 'R² fora (aninhada)',
              valor: r.aninhada ? fmt(r.aninhada.r_quadrado_media, 3) : '-',
              nota: r.aninhada ? `± ${fmt(r.aninhada.r_quadrado_dp, 3)}` : 'ative nas opções avançadas',
              ajuda: 'avaliacao_aninhada',
              destaque: true,
            },
            { rotulo: 'R² dentro da amostra', valor: fmt(melhor.r_quadrado, 3), nota: `ajustado ${fmt(melhor.r_quadrado_ajustado, 3)}`, ajuda: 'r2_ajustado' },
            { rotulo: 'Combinações avaliadas', valor: fmtInteiro(r.n_avaliadas), nota: `${fmtInteiro(r.n_rejeitadas_vif)} rejeitadas pelo VIF` },
            { rotulo: 'Amostra', valor: fmtInteiro(r.amostra.n), nota: `${r.amostra.ano}, população ≥ ${fmtInteiro(r.amostra.pop_minima)}` },
          ]}
        />
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <Painel
          titulo="Observado × previsto: OLS da melhor combinação"
          subtitulo={consulta.data && `${ROTULO_ESCALA(consulta.data.parametros.transformation)} Dentro da amostra; p-valores e IC otimistas (inferência pós-seleção).`}
          altura="h-[440px]"
          regioes
          sobreposicao={overlay}
          tabela={ols && <TabelaSimples cabecalho={['Município', 'Observado', 'Previsto']} linhas={ols.vetores_plot.observado_previsto.map(d => [d.unidade, fmt(d.observado, 2), fmt(d.previsto, 2)])} />}
        >
          {yy && <Grafico opcao={yy} rotulo="Taxa observada contra a prevista pela regressão com as variáveis escolhidas" />}
        </Painel>
        <div className="space-y-5">
          {melhor && (
            <Bloco titulo={<>Variáveis escolhidas <Ajuda chave="vif" /></>}>
              <TabelaSimples cabecalho={['Indicador', 'VIF']} linhas={melhor.variaveis.map(v => [nome(v), fmt(melhor.vif[v], 2)])} />
            </Bloco>
          )}
          {ols && (
            <Bloco titulo="Pressupostos do OLS da melhor">
              <TabelaTestes testes={[...linhasNormalidade(ols.diagnosticos.normalidade), linhaBreuschPagan(ols.diagnosticos.heterocedasticidade)]} />
            </Bloco>
          )}
        </div>
      </div>

      {r && (
        <Bloco titulo={`Ranking pelo critério (${NOME_CRITERIO[r.criterio as keyof typeof NOME_CRITERIO] ?? r.criterio})`}>
          <TabelaSimples
            colunasTexto={[1]}
            cabecalho={['#', 'Variáveis', 'VIF máx.', 'R²', 'R² aj.', 'AIC', 'BIC', 'RMSE fora', 'R² fora']}
            linhas={r.ranking.map(c => [
              c.posicao,
              <span className="whitespace-normal">{c.variaveis.map(nome).join(' · ')}</span>,
              fmt(c.vif_max, 2),
              fmt(c.r_quadrado, 3),
              fmt(c.r_quadrado_ajustado, 3),
              fmt(c.aic, 1),
              fmt(c.bic, 1),
              `${fmt(c.rmse_cv, 2)} ± ${fmt(c.rmse_cv_dp, 2)}`,
              fmt(c.r_quadrado_cv, 3),
            ])}
          />
        </Bloco>
      )}

      {ols && (
        <Bloco titulo={<>Coeficientes do OLS da melhor combinação (indicadores brutos) <Ajuda chave="ame" /></>}>
          <TabelaCoeficientes parametros={ols.parametros} nomeTermo={t => (t === 'Intercepto' ? t : nome(t))} comTransformacao={ols.metadados.transformacao_y !== 'nenhuma'} />
        </Bloco>
      )}
    </div>
  );
}
