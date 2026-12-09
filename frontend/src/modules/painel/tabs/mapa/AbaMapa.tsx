import { useMemo } from 'react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../core/api/client';
import { paramEnum, paramInteiro, paramTexto, useParametrosUrl, validarContraCarregados } from '../../../../core/hooks/useParametrosUrl';
import { Grafico } from '../../../../shared/charts/Grafico';
import { NOME_MAPA, useMalhaMunicipal, type IndiceMunicipios } from '../../../../shared/charts/malha';
import { CROMO, escaparHtml, tituloTooltipHtml, tooltipBase } from '../../../../shared/charts/temaEcharts';
import { BarraFiltros, MensagemErro, Seletor } from '../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../shared/components/estados/OverlayCarregando';
import { Bloco, TabelaSimples } from '../../../../shared/components/estatistica/Tabelas';
import { Painel } from '../../../../shared/components/ui/Painel';
import { useTema, type Tema } from '../../../../shared/tema/tema';
import { fmt, fmtInteiro } from '../../../../shared/utils/formatadores';
import { useIndicadores, useMapaIndicador, useMultinivel, useOLS } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';
import { FATORES_PCA } from '../../schemas/comum.schema';
import type { PayloadMultinivel, PayloadOLS } from '../../schemas/modelos.schema';

const INDICADOR_PADRAO = 'taxa_mvi';
const POP_AMOSTRA = 100_000;
const N_CLASSES = 7;

/**
 * Sentido de cada indicador para a cor do mapa: `ruim` (valor alto é desfavorável: violência,
 * pobreza, desigualdade, desemprego, carências), `bom` (valor alto é favorável) ou `neutro`
 * (contagens de população, sem direção). Indicador fora da lista: neutro.
 */
type Sentido = 'ruim' | 'bom' | 'neutro';
const SENTIDO: Record<string, Sentido> = {
  taxa_mvi: 'ruim', taxa_homicidios_datasus: 'ruim', homicidios_datasus: 'ruim', homicidios_feminino: 'ruim',
  homicidios_masculino: 'ruim', homicidios_15_29_anos_datasus: 'ruim', homicidios_masculino_15_29_anos: 'ruim',
  gini: 'ruim', theil: 'ruim', prop_pobres: 'ruim', prop_extrem_pobres: 'ruim', prop_vulneraveis_pobreza: 'ruim',
  taxa_desocup_18_mais: 'ruim', analfabetismo_15_anos: 'ruim', agua_esgotamento_inadequados: 'ruim',
  idhm: 'bom', esperanca_vida_nascer: 'bom', renda_percapita: 'bom', renda_percapita_5_mais_pobre: 'bom',
  renda_percapita_2_quinto_mais_pobre: 'bom', renda_percapita_3_quinto_mais_pobre: 'bom',
  renda_percapita_4_quinto_mais_pobre: 'bom', renda_40_porcento_mais_pobre: 'bom', ens_fund_25_anos_ou_mais: 'bom',
  ens_medio_25_anos_ou_mais: 'bom', ens_superior_25_anos_ou_mais: 'bom', pop_agua_encanada: 'bom', coleta_lixo: 'bom',
  rede_esgoto: 'bom', energia_eletrica: 'bom', formal_trab: 'bom', pop_ocup_fund_completo: 'bom',
  pop_ocup_medio_completo: 'bom', taxa_pea: 'bom',
};

// Rampas sequenciais de 7 passos, do claro (valor baixo) ao escuro (alto). A azul é a da paleta
// validada (passos 100 a 700); a vermelho-alaranjada e a violeta foram geradas em OKLCH com a
// mesma luminosidade de cada passo da azul (a ordem lida pela luminosidade é a mesma).
const RAMPA: Record<Sentido, readonly string[]> = {
  bom: ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'],
  ruim: ['#fcd7cf', '#f3b1a3', '#e98875', '#de5c45', '#bd432e', '#9d2e1b', '#721d0f'],
  neutro: ['#e2dbfa', '#c7baf1', '#ac97e8', '#9373e0', '#7a5ac0', '#6245a0', '#462f75'],
};
const NOME_SENTIDO: Record<Sentido, string> = {
  ruim: 'vermelho: valor alto é desfavorável',
  bom: 'azul: valor alto é favorável',
  neutro: 'violeta: indicador sem direção (contagem de população)',
};

// Divergente para resíduos: azul (observado abaixo do previsto) ↔ cinza ↔ vermelho (acima).
// No claro, os passos perto do zero clareiam até o cinza do fundo; no escuro, escurecem.
const DIVERGENTE: Record<Tema, readonly string[]> = {
  claro: ['#1757ac', '#6aabf1', '#cce3fd', '#e5e5e5', '#fcd7cf', '#e98875', '#9d2e1b'],
  escuro: ['#338ced', '#2a5f9e', '#25405f', '#383838', '#5e3536', '#8f4a4b', '#eb6263'],
};

const ESQUEMA = {
  camada: paramEnum('camada', ['indicador', 'residuos-multinivel', 'residuos-ols'], 'indicador'),
  indicador: paramTexto('mapa-indicador', { maxComprimento: 50, aparar: false }),
  anoMapa: paramInteiro('mapa-ano', { min: 2000, max: 2030, padrao: null }),
  recorte: paramEnum('recorte', ['todos', 'amostra'], 'todos'),
};

const NOME_CAMADA = {
  indicador: 'Indicador',
  'residuos-multinivel': 'Resíduos do multinível (RLMM-BC)',
  'residuos-ols': 'Resíduos da regressão linear (RLM-BC)',
} as const;

interface ValorMapa {
  cod: string;
  valor: number;
  detalhe?: string;
}

/** Pontos de corte por quantis, sem repetição (empates, como muitos zeros, reduzem as classes). */
function cortesQuantis(valores: number[], k: number): number[] {
  const ordenados = [...valores].sort((a, b) => a - b);
  const cortes = Array.from({ length: k - 1 }, (_, i) => ordenados[Math.floor(((i + 1) / k) * (ordenados.length - 1))]);
  return [...new Set(cortes)];
}

function opcaoMapa(dados: ValorMapa[], indice: IndiceMunicipios, pecas: object[], rotuloValor: string, tema: Tema): EChartsCoreOption {
  const porCodigo = new Map(dados.map(d => [d.cod, d]));
  return {
    animation: false,
    tooltip: {
      trigger: 'item',
      ...tooltipBase(),
      formatter: (p: { name: string }) => {
        const m = indice.get(p.name);
        const d = porCodigo.get(p.name);
        const titulo = m ? `${m.nome} - ${m.uf}` : p.name;
        return `${tituloTooltipHtml(titulo)}${escaparHtml(rotuloValor)}: <b>${d ? fmt(d.valor, 2) : 'sem dado'}</b>${d?.detalhe ? `<br/>${escaparHtml(d.detalhe)}` : ''}`;
      },
    },
    visualMap: {
      type: 'piecewise',
      pieces: pecas,
      left: 12,
      bottom: 12,
      itemWidth: 14,
      itemHeight: 10,
      textStyle: { fontSize: 11 },
      // Fundo semitransparente da superfície: a legenda continua legível sobre o mapa ampliado
      backgroundColor: `${CROMO[tema].superficie}d9`,
      padding: 8,
    },
    series: [
      {
        type: 'map',
        map: NOME_MAPA,
        nameProperty: 'cod_ibge',
        roam: true,
        scaleLimit: { min: 1, max: 40 },
        aspectScale: 0.95,
        // Sem dado, bordas e destaque vêm do tema registrado (claro ou escuro)
        select: { disabled: true },
        data: dados.map(d => ({ name: d.cod, value: d.valor })),
      },
    ],
  };
}

const faixa = (a: number, b: number, casas = 1) => `${fmt(a, casas)} a ${fmt(b, casas)}`;

/** Casas decimais da legenda pela amplitude dos valores (índices de 0 a 1 pedem mais casas). */
const casasPara = (valores: number[]) => {
  const amplitude = Math.max(...valores) - Math.min(...valores);
  return amplitude < 2 ? 3 : amplitude < 20 ? 2 : 1;
};

export function AbaMapa({ contexto }: { contexto: ContextoPainel }) {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
  const tema = useTema(e => e.tema);
  const malha = useMalhaMunicipal();
  const indicadores = useIndicadores();
  const indicador = validarContraCarregados(filtros.indicador, indicadores.isSuccess, v => indicadores.data?.some(i => i.cod_indicador === v) ?? false).valor ?? INDICADOR_PADRAO;
  const nomeIndicador = indicadores.data?.find(i => i.cod_indicador === indicador)?.nome_indicador ?? indicador;
  // A taxa tem série (2008–2022); os demais indicadores, só os anos de Censo com modelo
  const anosPossiveis = indicador === INDICADOR_PADRAO ? contexto.anosComY : [contexto.ano];
  const ano = filtros.anoMapa !== null && anosPossiveis.includes(filtros.anoMapa) ? filtros.anoMapa : contexto.ano;
  const ehIndicador = filtros.camada === 'indicador';
  const sentido: Sentido = SENTIDO[indicador] ?? 'neutro';

  const mapa = useMapaIndicador({ indicador, ano });
  // Mesmos payloads padrão das vistas de modelos: o resultado vem do cache se já foi calculado
  const payloadMultinivel: PayloadMultinivel = {
    ano_referencia: contexto.ano, features_x: [...FATORES_PCA], efeitos_aleatorios: ['fator_emprego'], grupo: 'uf',
    transformation: 'boxcox', reml: true, test_norm: 'shapiro-francia', ajuste_pca: contexto.ajuste, k_vizinhos: 5,
  };
  const payloadOLS: PayloadOLS = {
    ano_referencia: contexto.ano, features_x: [...FATORES_PCA], transformation: 'boxcox', cov_type: 'HC3',
    test_norm: 'shapiro-francia', ajuste_pca: contexto.ajuste, k_vizinhos: 5,
  };
  const multinivel = useMultinivel(payloadMultinivel, filtros.camada === 'residuos-multinivel' && contexto.ajuste !== null);
  const ols = useOLS(payloadOLS, filtros.camada === 'residuos-ols' && contexto.ajuste !== null);

  const camada = useMemo(() => {
    if (!malha.data) return null;
    if (ehIndicador) {
      if (!mapa.data) return null;
      const temPopulacao = mapa.data.dados.some(d => d.populacao !== null);
      const linhas = mapa.data.dados.filter(d => filtros.recorte === 'todos' || (d.populacao !== null && d.populacao >= POP_AMOSTRA));
      const dados: ValorMapa[] = linhas.map(d => ({ cod: String(d.cod_ibge), valor: d.valor, detalhe: d.populacao !== null ? `População: ${fmtInteiro(d.populacao)}` : undefined }));
      const valores = dados.map(d => d.valor);
      if (!valores.length) return { dados, pecas: [], temPopulacao, rotulo: nomeIndicador, titulo: `${nomeIndicador} (${mapa.data.parametros.ano})` };
      // Muitos zeros (municípios sem morte registrada no ano) viram uma classe própria; os
      // quantis ficam para os valores positivos, sem cortes repetidos
      const zeros = valores.filter(v => v === 0).length;
      const classeZero = zeros >= 0.05 * valores.length;
      const base = classeZero ? valores.filter(v => v !== 0) : valores;
      const k = classeZero ? N_CLASSES - 1 : N_CLASSES;
      const limites = [...new Set([Math.min(...base), ...cortesQuantis(base, k), Math.max(...base)])];
      const nFaixas = Math.max(limites.length - 1, 1);
      const casas = casasPara(base);
      const rampa = RAMPA[sentido];
      // A classe zero leva o passo mais claro; as faixas, os passos mais escuros
      const cores = rampa.slice(rampa.length - nFaixas);
      const faixas = limites.length > 1
        ? limites.slice(0, -1).map((a, i) => {
            const b = limites[i + 1];
            const ultima = i === limites.length - 2;
            return { [classeZero && i === 0 ? 'gt' : 'gte']: a, ...(ultima ? { lte: b } : { lt: b }), color: cores[i], label: faixa(a, b, casas) };
          })
        : [{ value: limites[0], color: cores[0], label: fmt(limites[0], casas) }];
      const pecas = classeZero ? [{ value: 0, color: rampa[0], label: `0 (sem registro: ${fmtInteiro(zeros)})` }, ...faixas] : faixas;
      return { dados, pecas, temPopulacao, rotulo: nomeIndicador, titulo: `${mapa.data.parametros.indicador === INDICADOR_PADRAO ? 'Taxa de MVI' : nomeIndicador} (${mapa.data.parametros.ano})` };
    }
    const fonte = filtros.camada === 'residuos-multinivel' ? multinivel.data?.dados.vetores_plot.observado_previsto : ols.data?.dados.vetores_plot.observado_previsto;
    if (!fonte) return null;
    const dados: ValorMapa[] = fonte
      .filter(d => d.cod_ibge !== null)
      .map(d => ({ cod: String(d.cod_ibge), valor: d.observado - d.previsto, detalhe: `Observado ${fmt(d.observado, 1)} · previsto ${fmt(d.previsto, 1)}` }));
    // Classes simétricas pelos quantis do resíduo absoluto (50%, 80% e 95%)
    const absolutos = dados.map(d => Math.abs(d.valor)).sort((a, b) => a - b);
    const q = (p: number) => absolutos[Math.floor(p * (absolutos.length - 1))];
    const [t1, t2, t3] = [q(0.5), q(0.8), q(0.95)];
    const limites = [-Infinity, -t3, -t2, -t1, t1, t2, t3, Infinity];
    const pecas = limites.slice(0, -1).map((a, i) => {
      const b = limites[i + 1];
      const label = !Number.isFinite(a) ? `< ${fmt(b, 1)}` : !Number.isFinite(b) ? `≥ ${fmt(a, 1)}` : faixa(a, b);
      return { ...(Number.isFinite(a) ? { gte: a } : {}), ...(Number.isFinite(b) ? { lt: b } : {}), color: DIVERGENTE[tema][i], label };
    });
    return { dados, pecas, temPopulacao: true, rotulo: 'Resíduo (observado − previsto)', titulo: NOME_CAMADA[filtros.camada] };
  }, [malha.data, ehIndicador, mapa.data, filtros.recorte, filtros.camada, nomeIndicador, multinivel.data, ols.data, sentido, tema]);

  const opcao = useMemo(() => (camada && malha.data && camada.pecas.length ? opcaoMapa(camada.dados, malha.data, camada.pecas, camada.rotulo, tema) : null), [camada, malha.data, tema]);
  const consultaAtiva = ehIndicador ? mapa : filtros.camada === 'residuos-multinivel' ? multinivel : ols;
  const carregando = malha.isFetching || consultaAtiva.isFetching;
  const erro = malha.isError ? malha.error : consultaAtiva.isError ? consultaAtiva.error : null;
  const extremos = camada ? [...camada.dados].sort((a, b) => b.valor - a.valor) : [];
  const nomeMunicipio = (cod: string) => {
    const m = malha.data?.get(cod);
    return m ? `${m.nome} - ${m.uf}` : cod;
  };

  return (
    <div className="space-y-5">
      <BarraFiltros>
        <Seletor
          rotulo="Camada"
          valor={filtros.camada}
          largura="w-72"
          opcoes={(Object.keys(NOME_CAMADA) as (keyof typeof NOME_CAMADA)[]).map(c => ({ valor: c, rotulo: NOME_CAMADA[c] }))}
          aoMudar={v => definirFiltros({ camada: v })}
        />
        {ehIndicador && (
          <>
            <Seletor
              rotulo="Indicador"
              valor={indicador}
              largura="w-72"
              opcoes={(indicadores.data ?? [{ cod_indicador: indicador, nome_indicador: indicador }]).map(i => ({ valor: i.cod_indicador, rotulo: i.nome_indicador }))}
              aoMudar={v => definirFiltros({ indicador: v === INDICADOR_PADRAO ? null : v, anoMapa: null })}
              desabilitado={!indicadores.isSuccess}
            />
            <Seletor rotulo="Ano" valor={ano} largura="w-28" opcoes={anosPossiveis.map(a => ({ valor: a, rotulo: String(a) }))} aoMudar={v => definirFiltros({ anoMapa: v === contexto.ano ? null : v })} />
            <Seletor
              rotulo="Municípios"
              valor={filtros.recorte}
              largura="w-56"
              opcoes={[{ valor: 'todos', rotulo: 'Todos com o dado' }, { valor: 'amostra', rotulo: 'Só a amostra (≥ 100 mil hab.)' }] as const}
              aoMudar={v => definirFiltros({ recorte: v })}
              desabilitado={camada !== null && !camada.temPopulacao}
            />
          </>
        )}
      </BarraFiltros>

      {erro && <MensagemErro texto={mensagemErroApi(erro, 'Falha ao carregar o mapa.')} />}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,3fr)_minmax(0,1fr)]">
        <Painel
          titulo={camada?.titulo ?? 'Mapa'}
          ajuda={ehIndicador ? 'quantis' : undefined}
          subtitulo={
            camada &&
            (ehIndicador
              ? `${fmtInteiro(camada.dados.length)} municípios com o dado; ${camada.pecas.length} classes por quantis, do claro (baixo) ao escuro (alto); ${NOME_SENTIDO[sentido]}. Cinza: sem dado. Role para aproximar e arraste para mover.`
              : `${fmtInteiro(camada.dados.length)} municípios da amostra. Vermelho: mais violência que a prevista; azul: menos (classes simétricas pelos quantis 50%, 80% e 95% do resíduo absoluto).`)
          }
          altura="h-[640px]"
          sobreposicao={carregando ? <OverlayCarregandoPainel /> : undefined}
          tabela={
            camada && (
              <TabelaSimples
                cabecalho={['Município', camada.rotulo]}
                linhas={[...extremos.slice(0, 15), ...extremos.slice(-15)].map(d => [nomeMunicipio(d.cod), fmt(d.valor, 2)])}
                rodape="Os 15 maiores e os 15 menores valores."
              />
            )
          }
        >
          {opcao && <Grafico opcao={opcao} rotulo={`Mapa coroplético: ${camada?.titulo ?? ''}`} />}
        </Painel>

        <div className="space-y-4">
          <Bloco titulo="Como ler">
            <ul className="list-disc pl-5 space-y-1.5 text-xs text-texto-2 leading-relaxed">
              <li>A cor marca a área do município, não a população: municípios extensos e pouco populosos dominam a imagem, e as capitais quase não aparecem. A tabela ajuda a ler os extremos.</li>
              {ehIndicador ? (
                <>
                  <li>A cor segue o sentido do indicador: vermelho-alaranjado quando valores altos são desfavoráveis (violência, pobreza, desigualdade, desemprego, carências), azul quando são favoráveis (renda, escolaridade, serviços) e violeta nas contagens de população. Em todas, o mais escuro é o valor mais alto.</li>
                  <li>Classes por quantis: cada cor reúne um número parecido de municípios, o que destaca a ordem, não a distância entre os valores.</li>
                </>
              ) : (
                <li>Aglomerados da mesma cor são a autocorrelação espacial dos resíduos que o I de Moran mede (aba Modelos): dependência regional que o modelo não capturou.</li>
              )}
              <li>Malha municipal 2024 do IBGE, simplificada (1% dos vértices, sem frestas entre vizinhos). Municípios criados depois do ano dos dados ficam sem dado.</li>
              <li>Associação entre territórios: o mapa não autoriza conclusões sobre indivíduos (falácia ecológica).</li>
            </ul>
          </Bloco>
        </div>
      </div>
    </div>
  );
}
