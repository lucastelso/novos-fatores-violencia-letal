import { useMemo } from 'react';
import { ScatterChart } from 'lucide-react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoObservadoPrevisto } from '../../../../../shared/charts/opcoes';
import { PainelGrafico } from '../../../../../shared/components/cards/PainelGrafico';
import { CaixasSelecao, LinhaControles, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { TabelaCoeficientes } from '../../../../../shared/components/estatistica/Resultados';
import { Bloco, GradeMetricas, ListaRessalvas, TabelaSimples, TabelaTestes } from '../../../../../shared/components/estatistica/Tabelas';
import { linhasNormalidade } from '../../../../../shared/components/estatistica/testes';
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
    () => (ols ? opcaoObservadoPrevisto(ols.vetores_plot.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade }))) : null),
    [ols],
  );
  const candidatasPossiveis = (indicadores.data ?? []).filter(i => !INDICADORES_DO_DESFECHO.has(i.cod_indicador));
  const sobreposicao = consulta.isFetching && <OverlayCarregandoPainel classeSpinner="text-amber-400" />;

  return (
    <div className="space-y-6">
      <LinhaControles>
        <Seletor rotulo="Variáveis" valor={filtros.nVariaveis} largura="w-28" opcoes={Array.from({ length: 10 }, (_, i) => ({ valor: i + 1, rotulo: String(i + 1) }))} aoMudar={v => definirFiltros({ nVariaveis: v })} />
        <Seletor rotulo="VIF máximo" valor={filtros.vifMaximo} largura="w-28" opcoes={(['5', '10', '20'] as const).map(v => ({ valor: v, rotulo: v }))} aoMudar={v => definirFiltros({ vifMaximo: v })} />
        <Seletor rotulo="Método" valor={filtros.metodo} largura="w-36" opcoes={(Object.keys(NOME_METODO) as (keyof typeof NOME_METODO)[]).map(m => ({ valor: m, rotulo: NOME_METODO[m] }))} aoMudar={v => definirFiltros({ metodo: v })} />
        <Seletor rotulo="Critério" valor={filtros.criterio} largura="w-44" opcoes={(Object.keys(NOME_CRITERIO) as (keyof typeof NOME_CRITERIO)[]).map(c => ({ valor: c, rotulo: NOME_CRITERIO[c] }))} aoMudar={v => definirFiltros({ criterio: v })} />
        <Seletor rotulo="Transformação de y" valor={filtros.transfSelecao} largura="w-36" opcoes={OPCOES_TRANSFORMACAO} aoMudar={v => definirFiltros({ transfSelecao: v })} />
        <Seletor rotulo="Avaliação aninhada" valor={filtros.aninhada ? 'sim' : 'nao'} largura="w-28" opcoes={[{ valor: 'nao', rotulo: 'Não' }, { valor: 'sim', rotulo: 'Sim' }] as const} aoMudar={v => definirFiltros({ aninhada: v === 'sim' })} />
      </LinhaControles>

      <Bloco titulo={personalizadas ? `Candidatas escolhidas (${filtros.candidatas.length})` : 'Candidatas: as 18 variáveis da PCA do TCC (padrão)'}>
        <CaixasSelecao
          rotulo="Indicadores do ano (o desfecho e as contagens de homicídio ficam de fora)"
          valores={personalizadas ? filtros.candidatas : VARIAVEIS_PCA_TCC}
          opcoes={candidatasPossiveis.map(i => ({ valor: i.cod_indicador, rotulo: i.nome_indicador }))}
          aoMudar={v => {
            const igualAoPadrao = v.length === VARIAVEIS_PCA_TCC.length && VARIAVEIS_PCA_TCC.every(c => v.includes(c));
            definirFiltros({ candidatas: igualAoPadrao ? null : v });
          }}
          minimo={2}
        />
      </Bloco>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha na seleção de variáveis.')} />}

      {r && melhor && (
        <GradeMetricas
          itens={[
            { rotulo: 'Melhor combinação', valor: `${melhor.variaveis.length} variáveis`, nota: `VIF máximo ${fmt(melhor.vif_max, 2)}` },
            { rotulo: 'R² fora (critério)', valor: fmt(melhor.r_quadrado_cv, 3), nota: `RMSE ${fmt(melhor.rmse_cv, 2)} ± ${fmt(melhor.rmse_cv_dp, 2)}` },
            {
              rotulo: 'R² fora (aninhada)',
              valor: r.aninhada ? fmt(r.aninhada.r_quadrado_media, 3) : '-',
              nota: r.aninhada ? `± ${fmt(r.aninhada.r_quadrado_dp, 3)} (seleção refeita em cada fold)` : 'ative a avaliação aninhada',
            },
            { rotulo: 'R² dentro / ajustado', valor: fmt(melhor.r_quadrado, 3), nota: `ajustado ${fmt(melhor.r_quadrado_ajustado, 3)}` },
            { rotulo: 'Combinações avaliadas', valor: fmtInteiro(r.n_avaliadas), nota: `${fmtInteiro(r.n_rejeitadas_vif)} rejeitadas pelo VIF` },
            { rotulo: 'Amostra', valor: fmtInteiro(r.amostra.n), nota: `${r.amostra.ano}, população ≥ ${fmtInteiro(r.amostra.pop_minima)}` },
          ]}
        />
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <PainelGrafico
          Icone={ScatterChart}
          classeIcone="text-amber-400"
          titulo="Observado × previsto: OLS da melhor combinação"
          subtitulo={consulta.data && `${ROTULO_ESCALA(consulta.data.parametros.transformation)} Dentro da amostra; p-valores e IC otimistas (inferência pós-seleção).`}
          altura="420px"
          sobreposicao={sobreposicao}
        >
          {yy && <Grafico opcao={yy} rotulo="Taxa observada contra a prevista pela regressão com as variáveis escolhidas" />}
        </PainelGrafico>
        <div className="space-y-4">
          {melhor && (
            <Bloco titulo="Variáveis escolhidas">
              <TabelaSimples cabecalho={['Indicador', 'VIF']} linhas={melhor.variaveis.map(v => [nome(v), fmt(melhor.vif[v], 2)])} />
            </Bloco>
          )}
          {ols && (
            <Bloco titulo="Pressupostos do OLS da melhor">
              <TabelaTestes
                testes={[
                  ...linhasNormalidade(ols.diagnosticos.normalidade),
                  { nome: ols.diagnosticos.heterocedasticidade.teste, hipoteseNula: 'variância constante', estatistica: ols.diagnosticos.heterocedasticidade.estatistica, p: ols.diagnosticos.heterocedasticidade.p_valor },
                ]}
              />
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

      {r && r.caminho.length > 0 && (
        <Bloco titulo={`Caminho do ${NOME_METODO[r.metodo as keyof typeof NOME_METODO] ?? r.metodo}`}>
          <TabelaSimples
            colunasTexto={[1, 2]}
            cabecalho={['Passo', 'Ação', 'Variável', 'Critério', 'VIF']}
            linhas={r.caminho.map((p, i) => [i + 1, NOME_ACAO[p.acao], p.acao === 'troca' ? `${nome(p.sai ?? '')} → ${nome(p.entra ?? '')}` : nome(p.variavel ?? ''), fmt(p.criterio, 3), fmt(p.vif, 2)])}
          />
        </Bloco>
      )}

      {r?.aninhada && (
        <Bloco titulo="Avaliação aninhada: a seleção refeita no treino de cada fold externo">
          <TabelaSimples
            colunasTexto={[1]}
            cabecalho={['Fold', 'Variáveis escolhidas', 'RMSE', 'R²']}
            linhas={r.aninhada.por_fold.map((f, i) => [i + 1, <span className="whitespace-normal">{f.variaveis.map(nome).join(' · ')}</span>, fmt(f.rmse, 2), fmt(f.r_quadrado, 3)])}
          />
        </Bloco>
      )}

      {ols && (
        <Bloco titulo="Coeficientes do OLS da melhor combinação (indicadores brutos)">
          <TabelaCoeficientes parametros={ols.parametros} nomeTermo={t => (t === 'Intercepto' ? t : nome(t))} comTransformacao={ols.metadados.transformacao_y !== 'nenhuma'} />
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
