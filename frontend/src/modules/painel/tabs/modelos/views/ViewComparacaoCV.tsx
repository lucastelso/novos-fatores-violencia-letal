import { useMemo, useState } from 'react';
import { mensagemErroApi } from '../../../../../core/api/client';
import { Grafico } from '../../../../../shared/charts/Grafico';
import { opcaoBarrasComErro, opcaoObservadoPrevisto } from '../../../../../shared/charts/opcoes';
import { SERIES } from '../../../../../shared/charts/temaEcharts';
import { BarraFiltros, CaixasSelecao, MensagemErro, Seletor } from '../../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../../shared/components/estados/OverlayCarregando';
import { BotaoRessalvas } from '../../../../../shared/components/estatistica/Ressalvas';
import { Bloco, TabelaSimples } from '../../../../../shared/components/estatistica/Tabelas';
import { Ajuda } from '../../../../../shared/components/ui/Ajuda';
import { Painel } from '../../../../../shared/components/ui/Painel';
import { regiaoDoCodigo, useCoresRegiao } from '../../../../../shared/regioes';
import { fmt, fmtInteiro } from '../../../../../shared/utils/formatadores';
import { useComparacaoModelos } from '../../../api/consultas';
import type { ModeloComparado, PayloadComparacao, ResultadoComparado } from '../../../schemas/modelos.schema';
import type { PropsView } from './tipos';

const NOME_MODELO: Record<ModeloComparado, string> = {
  rlm: 'RLM',
  log_rlm: 'Log-RLM',
  rlm_bc: 'RLM-BC',
  rf_tcc: 'Random forest (TCC)',
  rlmm_bc: 'Multinível (TCC)',
  rlmm_bc_intercepto: 'Multinível (só intercepto)',
};
const MODELOS = Object.keys(NOME_MODELO) as ModeloComparado[];
const nomeModelo = (m: string) => NOME_MODELO[m as ModeloComparado] ?? m;
const NOME_ESPECIFICACAO: Record<string, string> = { tcc: 'PCA do TCC', taxa_pea: 'Emprego como taxa de atividade' };
const POP_MINIMA = 100_000;
const chave = (x: ResultadoComparado) => `${x.modelo}|${x.especificacao}`;

export function ViewComparacaoCV({ contexto, filtros, definirFiltros }: PropsView) {
  const porRegiao = useCoresRegiao(e => e.ativo);
  const payload: PayloadComparacao = { ano_referencia: contexto.ano, pop_minima: POP_MINIMA, especificacoes: [...filtros.especificacoes], modelos: [...filtros.modelosCv] };
  const consulta = useComparacaoModelos(payload, true);
  const r = consulta.data?.dados;
  // Estado efêmero (qual modelo aparece no y × ŷ): fica fora da URL; guarda o modelo, não a posição
  const [selecionado, setSelecionado] = useState<string | null>(null);

  const graficos = useMemo(() => {
    if (!r) return null;
    const especs = [...new Set(r.resultados.map(x => x.especificacao))];
    const rotulo = (x: ResultadoComparado) => (especs.length > 1 ? `${nomeModelo(x.modelo)} · ${x.especificacao}` : nomeModelo(x.modelo));
    const series = especs.map((e, i) => ({
      nome: NOME_ESPECIFICACAO[e] ?? e,
      cor: SERIES[i],
      valores: r.resultados.map(x => (x.especificacao === e ? x.fora_amostra.r_quadrado.media : null)),
      erros: r.resultados.map(x => (x.especificacao === e ? x.fora_amostra.r_quadrado.dp : null)),
    }));
    // Eixo limitado a [−1; 1]: um modelo com dp enorme (Log-RLM, por São Paulo) não achata os demais
    const cortado = r.resultados.some(x => x.fora_amostra.r_quadrado.media - x.fora_amostra.r_quadrado.dp < -1);
    const barras = opcaoBarrasComErro(r.resultados.map(rotulo), series, 'R² fora da amostra (média ± dp dos folds)', v => fmt(v, 3), { min: -1, max: 1 });
    return { opcoes: r.resultados.map(x => ({ valor: chave(x), rotulo: rotulo(x) })), barras, cortado };
  }, [r]);
  const escolhido = r?.resultados.find(x => chave(x) === selecionado) ?? r?.resultados[0];
  const yy = useMemo(
    () => (escolhido ? opcaoObservadoPrevisto(escolhido.observado_previsto.map(d => ({ x: d.previsto, y: d.observado, rotulo: d.unidade, regiao: regiaoDoCodigo(d.cod_ibge) })), porRegiao) : null),
    [escolhido, porRegiao],
  );
  const overlay = consulta.isFetching ? <OverlayCarregandoPainel /> : undefined;
  const comMultinivel = filtros.modelosCv.some(m => m.startsWith('rlmm'));

  return (
    <div className="space-y-5">
      <BarraFiltros>
        <CaixasSelecao rotulo="Modelos" valores={filtros.modelosCv} opcoes={MODELOS.map(m => ({ valor: m, rotulo: NOME_MODELO[m] }))} aoMudar={v => definirFiltros({ modelosCv: v })} minimo={1} />
        <CaixasSelecao
          rotulo="Especificação da PCA"
          valores={filtros.especificacoes}
          opcoes={[{ valor: 'tcc', rotulo: NOME_ESPECIFICACAO.tcc }, { valor: 'taxa_pea', rotulo: NOME_ESPECIFICACAO.taxa_pea }] as const}
          aoMudar={v => definirFiltros({ especificacoes: v })}
          minimo={1}
        />
        {graficos && escolhido && <Seletor rotulo="Modelo no gráfico de dispersão" valor={chave(escolhido)} largura="w-72" opcoes={graficos.opcoes} aoMudar={setSelecionado} />}
        {r && <BotaoRessalvas ressalvas={r.ressalvas} />}
      </BarraFiltros>

      <p className="text-xs text-texto-3 leading-relaxed">
        Mesmas 15 partições (validação cruzada 5×3, semente 42) para todos os modelos; a PCA, a padronização e o λ da Box-Cox são ajustados só no treino de
        cada partição, a partir das variáveis brutas. {comMultinivel && 'O multinível roda no worker Julia, em paralelo aos demais, e deixa a comparação mais lenta.'}
      </p>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao comparar os modelos.')} />}

      <div className="grid gap-5 xl:grid-cols-2">
        <Painel
          titulo="Desempenho fora da amostra"
          ajuda="r2_fora"
          subtitulo={
            r &&
            `${r.amostra.ano} · ${fmtInteiro(r.amostra.n)} municípios com ${fmtInteiro(r.amostra.pop_minima)} habitantes ou mais. Negativo: pior que prever a média.${graficos?.cortado ? ' Eixo limitado a [−1; 1]; a tabela traz os valores completos.' : ''}`
          }
          altura="h-[440px]"
          sobreposicao={overlay}
        >
          {graficos && <Grafico opcao={graficos.barras} rotulo="R² fora da amostra de cada modelo" />}
        </Painel>

        <Painel
          titulo={escolhido ? `Observado × previsto fora da amostra: ${nomeModelo(escolhido.modelo)}` : 'Observado × previsto'}
          subtitulo="Cada município previsto por modelos que não o viram (média das repetições). Escala da taxa."
          altura="h-[440px]"
          regioes
          sobreposicao={overlay}
          tabela={escolhido && <TabelaSimples cabecalho={['Município', 'Observado', 'Previsto']} linhas={escolhido.observado_previsto.map(d => [d.unidade, fmt(d.observado, 2), fmt(d.previsto, 2)])} />}
        >
          {yy && <Grafico opcao={yy} rotulo="Taxa observada contra a prevista fora da amostra" />}
        </Painel>
      </div>

      {r && (
        <Bloco titulo={<>Métricas na escala da taxa <Ajuda chave="oof" /></>}>
          <TabelaSimples
            colunasTexto={[1]}
            cabecalho={['Modelo', 'Especificação', 'R² dentro', 'R² fora (folds)', 'RMSE fora', 'MAE fora', 'R² empilhado']}
            linhas={r.resultados.map(x => [
              nomeModelo(x.modelo),
              NOME_ESPECIFICACAO[x.especificacao] ?? x.especificacao,
              fmt(x.dentro_amostra.r_quadrado, 3),
              `${fmt(x.fora_amostra.r_quadrado.media, 3)} ± ${fmt(x.fora_amostra.r_quadrado.dp, 3)}`,
              `${fmt(x.fora_amostra.rmse.media, 2)} ± ${fmt(x.fora_amostra.rmse.dp, 2)}`,
              fmt(x.fora_amostra.mae.media, 2),
              fmt(x.oof.r_quadrado, 3),
            ])}
            rodape="Multinível: Box-Cox, intercepto aleatório por UF (no do TCC, também a inclinação de Emprego), REML e previsão condicional; um município cuja UF não está no treino recebe só os efeitos fixos. O dp alto do multinível do TCC vem de folds em que a inclinação aleatória extrapola."
          />
        </Bloco>
      )}
    </div>
  );
}
