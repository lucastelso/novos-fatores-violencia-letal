import { ArrowRight, BarChart3, GitCompare, Layers, Map, Sigma } from 'lucide-react';
import { GradeKpi } from '../../../../shared/components/ui/Kpi';
import { fmt, fmtInteiro } from '../../../../shared/utils/formatadores';
import { useAgregados } from '../../api/consultas';
import type { AbaPainel, ContextoPainel, SubModelo } from '../../contexto';

const POP_MINIMA = 100_000;

// Achados de 2010 verificados no código e nos testes (docs/achados_para_revisao.md)
const ACHADOS: { titulo: string; texto: string; destino: [AbaPainel, SubModelo?] }[] = [
  {
    titulo: 'Cinco fatores, pouca explicação',
    texto: 'A PCA resume 18 indicadores em cinco fatores (Pobreza e Desigualdade, Educação, Emprego, Infraestrutura, População). Na regressão linear, eles explicam 21% da variação da taxa entre municípios dentro da amostra e 11% fora dela.',
    destino: ['modelos', 'ols'],
  },
  {
    titulo: 'A UF concentra a variação',
    texto: 'No multinível, 35% da variância está entre UFs. Com o efeito estimado da UF, o modelo prevê fora da amostra bem melhor que o random forest (R² de 0,44 só com o intercepto da UF, contra 0,22); só com os fatores, prevê pior que a média.',
    destino: ['modelos', 'cv'],
  },
  {
    titulo: 'Dependência espacial',
    texto: 'A taxa é aglomerada no espaço (I de Moran = 0,57). Os fatores quase não reduzem essa estrutura (0,46 nos resíduos); o efeito da UF a reduz para 0,13. A região, acima da UF, explica pouco (4% da variância).',
    destino: ['mapa'],
  },
  {
    titulo: 'Números comparáveis',
    texto: 'Os destaques do estudo original (R² 0,617 do multinível e 0,683 do random forest) vinham de métricas, alvos e partições diferentes. Aqui, todos os modelos são medidos nas mesmas partições de validação cruzada.',
    destino: ['modelos', 'cv'],
  },
];

const ATALHOS: { titulo: string; texto: string; Icone: typeof Map; destino: [AbaPainel, SubModelo?] }[] = [
  { titulo: 'Descritivas', texto: 'Boxplots por UF e região, a amostra e a série 2008–2022.', Icone: BarChart3, destino: ['descritivas'] },
  { titulo: 'Comparação', texto: 'Dois indicadores lado a lado, com correlações.', Icone: GitCompare, destino: ['comparacao'] },
  { titulo: 'Mapa', texto: 'Indicadores e resíduos dos modelos no território.', Icone: Map, destino: ['mapa'] },
  { titulo: 'PCA temática', texto: 'Variância, cargas, VIF e correlações dos fatores.', Icone: Layers, destino: ['pca'] },
  { titulo: 'Modelos', texto: 'Regressão, multinível, random forest e comparação.', Icone: Sigma, destino: ['modelos', 'ols'] },
];

export function AbaVisaoGeral({ contexto, aoAbrirSobre }: { contexto: ContextoPainel; aoAbrirSobre: () => void }) {
  const agregados = useAgregados({ unidade_agrupamento: 'municipio', pop_minima: POP_MINIMA, ano: contexto.ano });
  const taxas = (agregados.data?.dados ?? []).filter(d => d.cod_indicador === 'taxa_mvi').map(d => d.valor_agregado).sort((a, b) => a - b);
  const media = taxas.length ? taxas.reduce((a, b) => a + b, 0) / taxas.length : null;
  const mediana = taxas.length ? (taxas[(taxas.length - 1) >> 1] + taxas[taxas.length >> 1]) / 2 : null;
  const anoDados = agregados.data?.parametros.ano ?? contexto.ano;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-borda bg-superficie p-5 shadow-sm">
        <h2 className="text-lg font-semibold text-texto">Fatores socioeconômicos da violência letal urbana</h2>
        <p className="mt-2 max-w-4xl text-sm leading-relaxed text-texto-2">
          Mortes violentas intencionais nos municípios brasileiros com 100 mil habitantes ou mais: os indicadores do Censo, a PCA que os resume em
          cinco fatores e os modelos que relacionam esses fatores à taxa de MVI, com todos os testes de validação. Os dados de 2010 estão completos;
          os de 2022 entram quando o Censo for carregado.{' '}
          <button type="button" onClick={aoAbrirSobre} className="text-acento hover:underline cursor-pointer">Sobre o estudo e ressalvas</button>
        </p>
      </section>

      <GradeKpi
        colunas="lg:grid-cols-4"
        itens={[
          { rotulo: `Municípios na amostra (${anoDados})`, valor: taxas.length ? fmtInteiro(taxas.length) : '-', nota: 'população ≥ 100 mil' },
          { rotulo: 'Taxa média de MVI', valor: fmt(media, 1), nota: 'por 100 mil habitantes' },
          { rotulo: 'Taxa mediana de MVI', valor: fmt(mediana, 1), nota: 'por 100 mil habitantes' },
          { rotulo: 'Variância entre UFs', valor: '35%', nota: 'ICC do modelo nulo (2010)', ajuda: 'icc' },
        ]}
      />

      <div>
        <h3 className="mb-3 text-sm font-semibold text-texto">Achados de 2010</h3>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {ACHADOS.map(a => (
            <article key={a.titulo} className="flex flex-col rounded-xl border border-borda bg-superficie p-4 shadow-sm">
              <h4 className="text-sm font-semibold text-texto">{a.titulo}</h4>
              <p className="mt-2 flex-1 text-sm leading-relaxed text-texto-2">{a.texto}</p>
              <button type="button" onClick={() => contexto.navegar(...a.destino)} className="mt-3 inline-flex items-center gap-1 self-start text-xs font-medium text-acento hover:underline cursor-pointer">
                Ver os dados <ArrowRight className="w-3.5 h-3.5" aria-hidden />
              </button>
            </article>
          ))}
        </div>
      </div>

      <div>
        <h3 className="mb-3 text-sm font-semibold text-texto">Explorar</h3>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {ATALHOS.map(a => (
            <button
              key={a.titulo}
              type="button"
              onClick={() => contexto.navegar(...a.destino)}
              className="group flex flex-col items-start gap-2 rounded-xl border border-borda bg-superficie p-4 text-left shadow-sm hover:border-acento/50 cursor-pointer"
            >
              <a.Icone className="w-5 h-5 text-acento" aria-hidden />
              <span className="text-sm font-semibold text-texto">{a.titulo}</span>
              <span className="text-xs leading-relaxed text-texto-3">{a.texto}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
