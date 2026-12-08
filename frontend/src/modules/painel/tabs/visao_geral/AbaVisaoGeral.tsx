import { Activity, MapPin, Users } from 'lucide-react';
import { KpiCardCompacto } from '../../../../shared/components/cards/KpiCardCompacto';
import { Bloco } from '../../../../shared/components/estatistica/Tabelas';
import { fmt, fmtInteiro } from '../../../../shared/utils/formatadores';
import { useAgregados } from '../../api/consultas';
import type { ContextoPainel } from '../../contexto';

const POP_MINIMA = 100_000;

// Achados de 2010 verificados no código e nos testes (docs/achados_para_revisao.md)
const ACHADOS: { titulo: string; texto: string }[] = [
  {
    titulo: 'Cinco fatores, pouca explicação',
    texto: 'A PCA temática resume 18 indicadores em cinco fatores (Pobreza e Desigualdade, Educação, Emprego, Infraestrutura e População). Na regressão linear, eles explicam 21% da variação da taxa entre municípios dentro da amostra e 11% fora dela.',
  },
  {
    titulo: 'A UF concentra a variação',
    texto: 'No modelo multinível, 35% da variância (escala Box-Cox) está entre UFs. Com o efeito estimado da UF, o modelo prevê, fora da amostra, R² de 0,39 (0,47 sem a inclinação aleatória do Emprego), contra 0,22 do random forest; só com os fatores, prevê pior que a média.',
  },
  {
    titulo: 'Dependência espacial',
    texto: 'A taxa é aglomerada no espaço (I de Moran = 0,57). Os fatores quase não reduzem essa estrutura (0,46 nos resíduos), e o intercepto de UF a reduz para 0,13: os erros-padrão dos modelos sem efeito regional são otimistas.',
  },
  {
    titulo: 'Números comparáveis',
    texto: 'Os destaques do estudo original (R² 0,617 do multinível e 0,683 do random forest) vinham de métricas, alvos e partições diferentes. Aqui, todos os modelos são medidos nas mesmas partições de validação cruzada.',
  },
];

const RESSALVAS = [
  'Associação não é causalidade: os resultados descrevem como a taxa varia entre municípios com perfis diferentes, não o efeito de mudar um fator.',
  'A unidade de análise é o município: nada aqui autoriza inferência sobre indivíduos (falácia ecológica).',
  'R² calculado na própria amostra mede aderência, não capacidade de previsão.',
];

export function AbaVisaoGeral({ contexto }: { contexto: ContextoPainel }) {
  const agregados = useAgregados({ unidade_agrupamento: 'municipio', pop_minima: POP_MINIMA, ano: contexto.ano });
  const taxas = (agregados.data?.dados ?? []).filter(d => d.cod_indicador === 'taxa_mvi').map(d => d.valor_agregado).sort((a, b) => a - b);
  const media = taxas.length ? taxas.reduce((a, b) => a + b, 0) / taxas.length : null;
  const mediana = taxas.length ? (taxas[(taxas.length - 1) >> 1] + taxas[taxas.length >> 1]) / 2 : null;
  const anoDados = agregados.data?.parametros.ano;

  return (
    <div className="space-y-6">
      <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-lg">
        <h2 className="text-lg font-bold text-white mb-2">Sobre o painel</h2>
        <p className="text-sm text-slate-300 leading-relaxed max-w-4xl">
          Este painel reproduz e estende um estudo sobre mortes violentas intencionais (MVI) nos municípios brasileiros com 100 mil
          habitantes ou mais. Os dados de 2010 estão completos: indicadores socioeconômicos do Censo, a PCA temática que os resume
          em cinco fatores e quatro modelos (regressão linear, com e sem transformação; regressão multinível por UF; random forest),
          com todos os testes de validação. Quando os dados do Censo de 2022 forem carregados, a mesma pesquisa poderá ser refeita.
        </p>
      </section>

      <div className="grid gap-4 md:grid-cols-3">
        <KpiCardCompacto rotulo={`Municípios na amostra (${anoDados ?? contexto.ano})`} valor={taxas.length ? fmtInteiro(taxas.length) : '-'} Icone={MapPin} classeFundoIcone="bg-sky-500/10" classeIcone="text-sky-400" />
        <KpiCardCompacto rotulo="Taxa média de MVI (por 100 mil)" valor={fmt(media, 1)} Icone={Activity} classeFundoIcone="bg-rose-500/10" classeIcone="text-rose-400" />
        <KpiCardCompacto rotulo="Taxa mediana de MVI (por 100 mil)" valor={fmt(mediana, 1)} Icone={Users} classeFundoIcone="bg-amber-500/10" classeIcone="text-amber-400" />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {ACHADOS.map(a => (
          <Bloco key={a.titulo} titulo={`2010 · ${a.titulo}`}>
            <p className="text-sm text-slate-300 leading-relaxed">{a.texto}</p>
          </Bloco>
        ))}
      </div>

      <Bloco titulo="Como ler os resultados">
        <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-300 leading-relaxed">
          {RESSALVAS.map(r => <li key={r}>{r}</li>)}
        </ul>
      </Bloco>
    </div>
  );
}
