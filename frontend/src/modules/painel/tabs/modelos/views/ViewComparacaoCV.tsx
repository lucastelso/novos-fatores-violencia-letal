import { useMemo, useState } from 'react';
import { BarChartHorizontal, ScatterChart } from 'lucide-react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoBarrasComErro, opcaoObservadoPrevisto } from '../../../../../shared/charts/opcoes';
import { SERIES } from '../../../../../shared/charts/temaEcharts';
import { PainelGrafico } from '../../../../../shared/components/cards/PainelGrafico';
import { CaixasSelecao, LinhaControles, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { Bloco, ListaRessalvas, TabelaSimples } from '../../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro } from '../../../../../shared/utils/formatadores';
import { useComparacaoModelos } from '../../../api/consultas';
import type { ModeloComparado, PayloadComparacao } from '../../../schemas/modelos.schema';
import type { PropsView } from './tipos';

const MODELOS: ModeloComparado[] = ['rlm', 'log_rlm', 'rlm_bc', 'rf_tcc'];
const NOME_MODELO: Record<string, string> = { rlm: 'RLM', log_rlm: 'Log-RLM', rlm_bc: 'RLM-BC', rf_tcc: 'Random forest (TCC)' };
const NOME_ESPECIFICACAO: Record<string, string> = { tcc: 'PCA do TCC', taxa_pea: 'Emprego como taxa de atividade' };
const POP_MINIMA = 100_000;

export function ViewComparacaoCV({ contexto, filtros, definirFiltros }: PropsView) {
  const payload: PayloadComparacao = { ano_referencia: contexto.ano, pop_minima: POP_MINIMA, especificacoes: [...filtros.especificacoes], modelos: MODELOS };
  const consulta = useComparacaoModelos(payload, true);
  const r = consulta.data?.dados;
  // Estado efêmero (qual modelo aparece no y × ŷ): fica fora da URL
  const [selecionado, setSelecionado] = useState(0);

  const graficos = useMemo(() => {
    if (!r) return null;
    const especs = [...new Set(r.resultados.map(x => x.especificacao))];
    const categorias = r.resultados.map(x => (especs.length > 1 ? `${NOME_MODELO[x.modelo] ?? x.modelo} · ${x.especificacao}` : NOME_MODELO[x.modelo] ?? x.modelo));
    const series = especs.map((e, i) => ({
      nome: NOME_ESPECIFICACAO[e] ?? e,
      cor: SERIES[i],
      valores: r.resultados.map(x => (x.especificacao === e ? x.fora_amostra.r_quadrado.media : null)),
      erros: r.resultados.map(x => (x.especificacao === e ? x.fora_amostra.r_quadrado.dp : null)),
    }));
    // Eixo limitado a [−1; 1]: um modelo com dp enorme (Log-RLM, por São Paulo) não achata os demais
    const cortado = r.resultados.some(x => x.fora_amostra.r_quadrado.media - x.fora_amostra.r_quadrado.dp < -1);
    const barras = opcaoBarrasComErro(categorias, series, 'R² fora da amostra (média ± dp dos folds)', v => fmt(v, 3), { min: -1, max: 1 });
    return { categorias, barras, cortado };
  }, [r]);
  const escolhido = r?.resultados[Math.min(selecionado, (r?.resultados.length ?? 1) - 1)];
  const yy = useMemo(() => (escolhido ? opcaoObservadoPrevisto(escolhido.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade }))) : null), [escolhido]);
  const sobreposicao = consulta.isFetching && <OverlayCarregandoPainel classeSpinner="text-amber-400" />;

  return (
    <div className="space-y-6">
      <LinhaControles>
        <CaixasSelecao
          rotulo="Especificação da PCA"
          valores={filtros.especificacoes}
          opcoes={[{ valor: 'tcc', rotulo: NOME_ESPECIFICACAO.tcc }, { valor: 'taxa_pea', rotulo: NOME_ESPECIFICACAO.taxa_pea }] as const}
          aoMudar={v => definirFiltros({ especificacoes: v })}
          minimo={1}
        />
        <p className="text-xs text-slate-400 max-w-2xl">
          Mesmas 15 partições (validação cruzada 5×3, semente 42) para todos os modelos; a PCA, a padronização e o λ da Box-Cox são
          ajustados só no treino de cada partição, a partir das variáveis brutas. A comparação leva alguns segundos.
        </p>
      </LinhaControles>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao comparar os modelos.')} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <PainelGrafico
          Icone={BarChartHorizontal}
          classeIcone="text-amber-400"
          titulo="Desempenho fora da amostra"
          subtitulo={r && `${r.amostra.ano} · ${fmtInteiro(r.amostra.n)} municípios com ${fmtInteiro(r.amostra.pop_minima)} habitantes ou mais. Valores negativos: pior que prever a média.${graficos?.cortado ? ' Eixo limitado a [−1; 1]; a tabela traz os valores completos.' : ''}`}
          altura="360px"
          sobreposicao={sobreposicao}
        >
          {graficos && <Grafico opcao={graficos.barras} rotulo="R² fora da amostra de cada modelo" />}
        </PainelGrafico>

        <PainelGrafico
          Icone={ScatterChart}
          classeIcone="text-amber-400"
          titulo={escolhido ? `Observado × previsto fora da amostra: ${NOME_MODELO[escolhido.modelo] ?? escolhido.modelo} (${escolhido.especificacao})` : 'Observado × previsto'}
          subtitulo="Cada município previsto por modelos que não o viram (média das repetições). Escala da taxa."
          altura="360px"
          sobreposicao={sobreposicao}
        >
          {yy && <Grafico opcao={yy} rotulo="Taxa observada contra a prevista fora da amostra" />}
        </PainelGrafico>
      </div>

      {r && graficos && (
        <Bloco titulo="Métricas na escala da taxa">
          <div className="mb-3">
            <Seletor rotulo="Modelo no gráfico de dispersão" valor={Math.min(selecionado, r.resultados.length - 1)} largura="w-72" opcoes={graficos.categorias.map((c, i) => ({ valor: i, rotulo: c }))} aoMudar={setSelecionado} />
          </div>
          <TabelaSimples
            colunasTexto={[1]}
            cabecalho={['Modelo', 'Especificação', 'R² dentro', 'R² fora (folds)', 'RMSE fora', 'MAE fora', 'R² empilhado']}
            linhas={r.resultados.map(x => [
              NOME_MODELO[x.modelo] ?? x.modelo,
              x.especificacao,
              fmt(x.dentro_amostra.r_quadrado, 3),
              `${fmt(x.fora_amostra.r_quadrado.media, 3)} ± ${fmt(x.fora_amostra.r_quadrado.dp, 3)}`,
              `${fmt(x.fora_amostra.rmse.media, 2)} ± ${fmt(x.fora_amostra.rmse.dp, 2)}`,
              fmt(x.fora_amostra.mae.media, 2),
              fmt(x.oof.r_quadrado, 3),
            ])}
            rodape="O multinível é avaliado nas mesmas partições na sua própria aba (R² fora com o efeito da UF), ainda sobre os escores da PCA da amostra inteira."
          />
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
