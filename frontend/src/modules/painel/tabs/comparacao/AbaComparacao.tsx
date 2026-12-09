import { useMemo } from 'react';
import { mensagemErroApi } from '../../../../core/api/client';
import { paramEnum, paramInteiro, paramTexto, useParametrosUrl, validarContraCarregados } from '../../../../core/hooks/useParametrosUrl';
import { Grafico } from '../../../../shared/charts/Grafico';
import { opcaoDispersao } from '../../../../shared/charts/opcoes';
import { BarraFiltros, MensagemErro, Seletor } from '../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../shared/components/estados/OverlayCarregando';
import { TabelaSimples } from '../../../../shared/components/estatistica/Tabelas';
import { GradeKpi } from '../../../../shared/components/ui/Kpi';
import { Painel } from '../../../../shared/components/ui/Painel';
import { regiaoDoRotulo, useCoresRegiao } from '../../../../shared/regioes';
import { fmt, fmtInteiro } from '../../../../shared/utils/formatadores';
import { useComparacaoIndicadores, useIndicadores } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';

const PADRAO_X = 'gini';
const PADRAO_Y = 'taxa_mvi';
const POPULACOES = [20_000, 50_000, 100_000, 200_000, 500_000] as const;

const ESQUEMA = {
  x: paramTexto('x', { maxComprimento: 50, aparar: false }),
  y: paramTexto('y', { maxComprimento: 50, aparar: false }),
  agrupar: paramEnum('agrupar', ['municipio', 'uf', 'regiao'], 'municipio'),
  norm: paramEnum('norm', ['nenhuma', 'log', 'zscore'], 'nenhuma'),
  pop: paramInteiro('pop', { min: 20_000, max: 1_000_000, padrao: 100_000 }),
};

const NOME_NORMALIZACAO = { nenhuma: 'sem transformação', log: 'ln(x + 1)', zscore: 'escore z' } as const;
const NOME_UNIDADES = { municipio: 'municípios', uf: 'UFs', regiao: 'regiões' } as const;

const pearson = (x: number[], y: number[]) => {
  const n = x.length;
  if (n < 3) return null;
  const mx = x.reduce((a, b) => a + b, 0) / n;
  const my = y.reduce((a, b) => a + b, 0) / n;
  let sxy = 0, sxx = 0, syy = 0;
  for (let i = 0; i < n; i++) {
    sxy += (x[i] - mx) * (y[i] - my);
    sxx += (x[i] - mx) ** 2;
    syy += (y[i] - my) ** 2;
  }
  return sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : null;
};

// Postos com empates pela média (para o ρ de Spearman)
const postos = (v: number[]) => {
  const ordem = v.map((valor, i) => ({ valor, i })).sort((a, b) => a.valor - b.valor);
  const r = new Array<number>(v.length);
  for (let i = 0; i < ordem.length; ) {
    let j = i;
    while (j + 1 < ordem.length && ordem[j + 1].valor === ordem[i].valor) j++;
    for (let k = i; k <= j; k++) r[ordem[k].i] = (i + j) / 2 + 1;
    i = j + 1;
  }
  return r;
};

export function AbaComparacao({ contexto }: { contexto: ContextoPainel }) {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
  const porRegiao = useCoresRegiao(e => e.ativo);
  const indicadores = useIndicadores();
  const existe = (v: string) => indicadores.data?.some(i => i.cod_indicador === v) ?? false;
  const x = validarContraCarregados(filtros.x, indicadores.isSuccess, existe).valor ?? PADRAO_X;
  const y = validarContraCarregados(filtros.y, indicadores.isSuccess, existe).valor ?? PADRAO_Y;
  const nome = (cod: string) => indicadores.data?.find(i => i.cod_indicador === cod)?.nome_indicador ?? cod;

  const consulta = useComparacaoIndicadores({
    indicador1: x,
    indicador2: y,
    unidade_agrupamento: filtros.agrupar,
    ano: contexto.ano,
    pop_minima: filtros.pop,
    normalizacao: filtros.norm,
  });
  const p = consulta.data?.parametros;

  const resultado = useMemo(() => {
    if (!consulta.data) return null;
    const pares = consulta.data.dados;
    const xs = pares.map(d => d.valor_indicador_1);
    const ys = pares.map(d => d.valor_indicador_2);
    const { indicador1, indicador2, normalizacao } = consulta.data.parametros;
    const sufixo = normalizacao === 'nenhuma' ? '' : ` (${NOME_NORMALIZACAO[normalizacao]})`;
    const nomeX = `${nome(indicador1)}${sufixo}`;
    const nomeY = `${nome(indicador2)}${sufixo}`;
    const opcao = opcaoDispersao(
      pares.map(d => ({ x: d.valor_indicador_1, y: d.valor_indicador_2, rotulo: d.unidade, regiao: regiaoDoRotulo(d.unidade) })),
      { nomeX, nomeY, porRegiao, tamanho: pares.length > 100 ? 8 : 12 },
    );
    return { pares, n: pares.length, r: pearson(xs, ys), rho: pearson(postos(xs), postos(ys)), opcao, nomeX, nomeY };
    // nome depende só da lista de indicadores
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [consulta.data, indicadores.data, porRegiao]);

  const opcoesIndicadores = (indicadores.data ?? []).map(i => ({ valor: i.cod_indicador, rotulo: i.nome_indicador }));

  return (
    <div className="space-y-5">
      <BarraFiltros
        avancado={
          <>
            <Seletor
              rotulo="População mínima"
              valor={filtros.pop}
              largura="w-44"
              opcoes={(POPULACOES.includes(filtros.pop as (typeof POPULACOES)[number]) ? POPULACOES : [...POPULACOES, filtros.pop]).map(v => ({ valor: v, rotulo: fmtInteiro(v) }))}
              aoMudar={v => definirFiltros({ pop: v })}
            />
            <Seletor
              rotulo="Transformação dos dois indicadores"
              valor={filtros.norm}
              largura="w-56"
              opcoes={[{ valor: 'nenhuma', rotulo: 'Nenhuma' }, { valor: 'log', rotulo: 'ln(x + 1)' }, { valor: 'zscore', rotulo: 'Escore z' }] as const}
              aoMudar={v => definirFiltros({ norm: v })}
            />
          </>
        }
      >
        <Seletor rotulo="Eixo x" valor={x} largura="w-72" opcoes={opcoesIndicadores.length ? opcoesIndicadores : [{ valor: x, rotulo: x }]} aoMudar={v => definirFiltros({ x: v === PADRAO_X ? null : v })} desabilitado={!indicadores.isSuccess} />
        <Seletor rotulo="Eixo y" valor={y} largura="w-72" opcoes={opcoesIndicadores.length ? opcoesIndicadores : [{ valor: y, rotulo: y }]} aoMudar={v => definirFiltros({ y: v === PADRAO_Y ? null : v })} desabilitado={!indicadores.isSuccess} />
        <Seletor
          rotulo="Unidade"
          valor={filtros.agrupar}
          largura="w-36"
          opcoes={[{ valor: 'municipio', rotulo: 'Município' }, { valor: 'uf', rotulo: 'UF' }, { valor: 'regiao', rotulo: 'Região' }] as const}
          aoMudar={v => definirFiltros({ agrupar: v })}
        />
      </BarraFiltros>

      {consulta.isError && <MensagemErro texto={mensagemErroApi(consulta.error, 'Falha ao comparar os indicadores.')} />}

      {resultado && (
        <GradeKpi
          colunas="lg:grid-cols-4"
          itens={[
            { rotulo: 'Unidades', valor: fmtInteiro(resultado.n), nota: p && `${NOME_UNIDADES[p.unidade_agrupamento]}, ≥ ${fmtInteiro(p.pop_minima)} hab.` },
            { rotulo: 'r de Pearson', valor: fmt(resultado.r, 3), nota: 'associação linear', ajuda: 'pearson' },
            { rotulo: 'ρ de Spearman', valor: fmt(resultado.rho, 3), nota: 'associação monotônica', ajuda: 'pearson' },
            { rotulo: 'Transformação', valor: p ? NOME_NORMALIZACAO[p.normalizacao] : '-', nota: 'nas opções avançadas' },
          ]}
        />
      )}

      <Painel
        titulo={resultado ? `${resultado.nomeY} × ${resultado.nomeX}` : 'Comparação'}
        subtitulo={p && `${p.ano} · ${NOME_UNIDADES[p.unidade_agrupamento]} com ${fmtInteiro(p.pop_minima)} habitantes ou mais. Correlação entre territórios: não indica causa nem vale para indivíduos.`}
        altura="h-[520px]"
        regioes
        sobreposicao={consulta.isFetching ? <OverlayCarregandoPainel /> : undefined}
        tabela={resultado && <TabelaSimples cabecalho={['Unidade', resultado.nomeX, resultado.nomeY]} linhas={resultado.pares.map(d => [d.unidade, fmt(d.valor_indicador_1, 2), fmt(d.valor_indicador_2, 2)])} />}
      >
        {resultado && <Grafico opcao={resultado.opcao} rotulo={`Dispersão de ${resultado.nomeY} contra ${resultado.nomeX}`} />}
      </Painel>
    </div>
  );
}
