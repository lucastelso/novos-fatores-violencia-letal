import { useMemo } from 'react';
import { Map as IconeMapa } from 'lucide-react';
import type { EChartsCoreOption } from 'echarts/core';
import { mensagemErroApi } from '../../../../core/api/client';
import { paramEnum, paramInteiro, paramTexto, useParametrosUrl, validarContraCarregados } from '../../../../core/hooks/useParametrosUrl';
import { Grafico } from '../../../../shared/charts/Grafico';
import { NOME_MAPA, useMalhaMunicipal, type IndiceMunicipios } from '../../../../shared/charts/malha';
import { COR, escaparHtml, tituloTooltipHtml, tooltipEscuro } from '../../../../shared/charts/temaEcharts';
import { PainelGrafico } from '../../../../shared/components/cards/PainelGrafico';
import { LinhaControles, MensagemErro, Seletor } from '../../../../shared/components/controles/Controles';
import { OverlayCarregandoPainel } from '../../../../shared/components/estados/OverlayCarregando';
import { Bloco, TabelaSimples } from '../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro } from '../../../../shared/utils/formatadores';
import { useIndicadores, useMapaIndicador, useMultinivel, useOLS } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';
import { FATORES_PCA } from '../../schemas/comum.schema';
import type { PayloadMultinivel, PayloadOLS } from '../../schemas/modelos.schema';

const INDICADOR_PADRAO = 'taxa_mvi';
const POP_AMOSTRA = 100_000;
const N_CLASSES = 7;
// Sequencial azul (escuro = valor baixo, recua para o fundo; claro = alto), da paleta validada
const SEQUENCIAL_7 = ['#0e3d7e', '#1757ac', '#2370cd', '#338ced', '#6aabf1', '#9dc8f7', '#cce3fd'];
// Divergente: azul (observado abaixo do previsto) ↔ cinza ↔ vermelho (acima)
const DIVERGENTE_7 = ['#338ced', '#2a5f9e', '#25405f', '#383838', '#5e3536', '#8f4a4b', '#eb6263'];
const SEM_DADO = '#1e293b';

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

function opcaoMapa(dados: ValorMapa[], indice: IndiceMunicipios, pecas: object[], rotuloValor: string): EChartsCoreOption {
  const porCodigo = new Map(dados.map(d => [d.cod, d]));
  return {
    animation: false,
    tooltip: {
      trigger: 'item',
      ...tooltipEscuro(),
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
      textStyle: { color: COR.tintaSecundaria, fontSize: 11 },
      backgroundColor: 'rgba(2,6,23,0.75)',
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
        itemStyle: { areaColor: SEM_DADO, borderColor: '#020617', borderWidth: 0.2 },
        emphasis: { label: { show: false }, itemStyle: { areaColor: '#f1f5f9' } },
        select: { disabled: true },
        data: dados.map(d => ({ name: d.cod, value: d.valor })),
      },
    ],
  };
}

const faixa = (a: number, b: number) => `${fmt(a, 1)} a ${fmt(b, 1)}`;

export function AbaMapa({ contexto }: { contexto: ContextoPainel }) {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
  const malha = useMalhaMunicipal();
  const indicadores = useIndicadores();
  const indicador = validarContraCarregados(filtros.indicador, indicadores.isSuccess, v => indicadores.data?.some(i => i.cod_indicador === v) ?? false).valor ?? INDICADOR_PADRAO;
  const nomeIndicador = indicadores.data?.find(i => i.cod_indicador === indicador)?.nome_indicador ?? indicador;
  // A taxa tem série (2008–2022); os demais indicadores, só os anos de Censo com modelo
  const anosPossiveis = indicador === INDICADOR_PADRAO ? contexto.anosComY : [contexto.ano];
  const ano = filtros.anoMapa !== null && anosPossiveis.includes(filtros.anoMapa) ? filtros.anoMapa : contexto.ano;
  const ehIndicador = filtros.camada === 'indicador';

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
      const cores = SEQUENCIAL_7.slice(SEQUENCIAL_7.length - nFaixas);
      const faixas = limites.length > 1
        ? limites.slice(0, -1).map((a, i) => {
            const b = limites[i + 1];
            const ultima = i === limites.length - 2;
            return { [classeZero && i === 0 ? 'gt' : 'gte']: a, ...(ultima ? { lte: b } : { lt: b }), color: cores[i], label: faixa(a, b) };
          })
        : [{ value: limites[0], color: cores[0], label: fmt(limites[0], 1) }];
      const pecas = classeZero ? [{ value: 0, color: SEQUENCIAL_7[0], label: `0 (sem registro: ${fmtInteiro(zeros)})` }, ...faixas] : faixas;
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
      return { ...(Number.isFinite(a) ? { gte: a } : {}), ...(Number.isFinite(b) ? { lt: b } : {}), color: DIVERGENTE_7[i], label };
    });
    return { dados, pecas, temPopulacao: true, rotulo: 'Resíduo (observado − previsto)', titulo: NOME_CAMADA[filtros.camada] };
  }, [malha.data, ehIndicador, mapa.data, filtros.recorte, filtros.camada, nomeIndicador, multinivel.data, ols.data]);

  const opcao = useMemo(() => (camada && malha.data && camada.pecas.length ? opcaoMapa(camada.dados, malha.data, camada.pecas, camada.rotulo) : null), [camada, malha.data]);
  const consultaAtiva = ehIndicador ? mapa : filtros.camada === 'residuos-multinivel' ? multinivel : ols;
  const carregando = malha.isFetching || consultaAtiva.isFetching;
  const erro = malha.isError ? malha.error : consultaAtiva.isError ? consultaAtiva.error : null;
  const extremos = camada ? [...camada.dados].sort((a, b) => b.valor - a.valor) : [];
  const nomeMunicipio = (cod: string) => {
    const m = malha.data?.get(cod);
    return m ? `${m.nome} - ${m.uf}` : cod;
  };

  return (
    <div className="space-y-6">
      <LinhaControles>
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
      </LinhaControles>

      {erro && <MensagemErro texto={mensagemErroApi(erro, 'Falha ao carregar o mapa.')} />}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,1fr)]">
        <PainelGrafico
          Icone={IconeMapa}
          classeIcone="text-sky-400"
          titulo={camada?.titulo ?? 'Mapa'}
          subtitulo={
            camada &&
            (ehIndicador
              ? `${fmtInteiro(camada.dados.length)} municípios com o dado; ${camada.pecas.length} classes por quantis (cada uma com ~1/${camada.pecas.length} dos municípios). Cinza: sem dado. Role para aproximar e arraste para mover.`
              : `${fmtInteiro(camada.dados.length)} municípios da amostra. Vermelho: mais violência que a prevista; azul: menos (classes simétricas pelos quantis 50%, 80% e 95% do resíduo absoluto).`)
          }
          altura="640px"
          sobreposicao={carregando && <OverlayCarregandoPainel classeSpinner="text-sky-400" />}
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
        </PainelGrafico>

        <div className="space-y-4">
          <Bloco titulo="Como ler">
            <ul className="list-disc pl-5 space-y-1.5 text-xs text-slate-400 leading-relaxed">
              <li>A cor marca a área do município, não a população: municípios extensos e pouco populosos dominam a imagem, e as capitais quase não aparecem. A tabela ajuda a ler os extremos.</li>
              {ehIndicador ? (
                <li>Classes por quantis: cada cor reúne um número parecido de municípios, o que destaca a ordem, não a distância entre os valores.</li>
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
