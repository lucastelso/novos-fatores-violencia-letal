import { lazy, Suspense, useState } from 'react';
import { BarChart3, BookOpen, Boxes, GitCompare, Info, Layers, Map, Sigma } from 'lucide-react';
import { mensagemErroApi } from '../../../core/api/client';
import { paramEnum, paramInteiro, paramTexto, useParametrosUrl, validarContraCarregados } from '../../../core/hooks/useParametrosUrl';
import { MensagemErro, Seletor } from '../../../shared/components/controles/Controles';
import { ListaRessalvas } from '../../../shared/components/estatistica/Tabelas';
import { Modal } from '../../../shared/components/ui/Modal';
import { AppShell, type GrupoNavegacao } from '../../../shared/layouts/AppShell';
import { useAnos } from '../api/consultas';
import type { AbaPainel, ContextoPainel, SubModelo } from '../contexto';
import { AbaVisaoGeral } from '../tabs/visao_geral/AbaVisaoGeral';

// Abas com gráficos carregam sob demanda: a visão geral abre sem baixar o ECharts
const AbaDescritivas = lazy(() => import('../tabs/descritivas/AbaDescritivas').then(m => ({ default: m.AbaDescritivas })));
const AbaComparacao = lazy(() => import('../tabs/comparacao/AbaComparacao').then(m => ({ default: m.AbaComparacao })));
const AbaPCA = lazy(() => import('../tabs/pca/AbaPCA').then(m => ({ default: m.AbaPCA })));
const AbaModelos = lazy(() => import('../tabs/modelos/AbaModelos').then(m => ({ default: m.AbaModelos })));
const AbaMapa = lazy(() => import('../tabs/mapa/AbaMapa').then(m => ({ default: m.AbaMapa })));

const ABAS = ['visao-geral', 'descritivas', 'comparacao', 'mapa', 'pca', 'modelos', 'anos'] as const;
const MODELOS = ['ols', 'multinivel', 'rf', 'cv', 'selecao'] as const;

// Esquema dos parâmetros globais (constante de módulo). `modelo` é o mesmo da aba Modelos.
const ESQUEMA = {
  aba: paramEnum('aba', ABAS, 'visao-geral'),
  modelo: paramEnum('modelo', MODELOS, 'ols'),
  ano: paramInteiro('ano', { min: 2000, max: 2030, padrao: 2010 }),
  ajuste: paramTexto('ajuste', { maxComprimento: 50, aparar: false }),
};

const NOME_MODELO: Record<SubModelo, string> = {
  ols: 'Regressão linear',
  multinivel: 'Multinível',
  rf: 'Random forest',
  cv: 'Comparação de modelos',
  selecao: 'Seleção de variáveis',
};

const TITULOS: Record<AbaPainel, [string, string]> = {
  'visao-geral': ['Visão geral', 'O estudo, os achados de 2010 e como ler o painel'],
  descritivas: ['Descritivas', 'Distribuição dos indicadores por UF e região e a série da taxa de MVI'],
  comparacao: ['Comparação de indicadores', 'Associação entre dois indicadores entre municípios, UFs ou regiões'],
  mapa: ['Mapa', 'Indicadores e resíduos dos modelos por município'],
  pca: ['PCA temática', 'Os 18 indicadores do estudo resumidos em cinco fatores'],
  modelos: ['Modelos', 'Ajuste, previsão e todos os testes de validação'],
  anos: ['2010 × 2022', 'Comparação entre os Censos'],
};

const MOTIVO_ANOS = 'Disponível quando os dados de 2022 (Censo) forem carregados e a PCA de 2022 for gerada.';

const RESSALVAS_GERAIS = [
  'Associação não é causalidade: os resultados descrevem como a taxa varia entre municípios com perfis diferentes, não o efeito de mudar um fator.',
  'A unidade de análise é o município: nada aqui autoriza inferência sobre indivíduos (falácia ecológica).',
  'R² calculado na própria amostra mede aderência, não capacidade de previsão; para comparar modelos, use o R² fora da amostra.',
  'Os dados são públicos e agregados; os detalhes de método estão na documentação do projeto.',
];

export default function PainelPage() {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
  const [sobreAberto, setSobreAberto] = useState(false);
  const anos = useAnos();

  // Anos com modelo = anos com algum ajuste da PCA; o da URL vale se existir entre eles
  const anosModelo = (anos.data ?? []).filter(a => a.ajustes.length > 0);
  const anoValidado = validarContraCarregados(filtros.ano, anos.isSuccess, v => anosModelo.some(a => a.ano === v));
  const ano = anoValidado.valor ?? anosModelo.at(-1)?.ano ?? 2010;
  const anoInfo = anos.data?.find(a => a.ano === ano);
  const ajusteValidado = validarContraCarregados(filtros.ajuste, anos.isSuccess, v => anoInfo?.ajustes.includes(v) ?? false);
  const ajuste = ajusteValidado.valor ?? anoInfo?.ajuste_padrao ?? null;
  const temComparacaoAnos = anosModelo.length >= 2;

  const navegar = (aba: AbaPainel, modelo?: SubModelo) => definirFiltros({ aba, ...(modelo ? { modelo } : {}) }, { historico: 'empilhar' });
  const contexto: ContextoPainel = {
    ano,
    ajuste,
    anoInfo,
    anosComY: (anos.data ?? []).filter(a => a.tem_y).map(a => a.ano),
    navegar,
  };

  const grupos: GrupoNavegacao[] = [
    { titulo: 'Panorama', itens: [{ id: 'visao-geral', rotulo: 'Visão geral', Icone: BookOpen }] },
    {
      titulo: 'Dados',
      itens: [
        { id: 'descritivas', rotulo: 'Descritivas', Icone: BarChart3 },
        { id: 'comparacao', rotulo: 'Comparação', Icone: GitCompare },
        { id: 'mapa', rotulo: 'Mapa', Icone: Map },
      ],
    },
    {
      titulo: 'Análise',
      itens: [
        { id: 'pca', rotulo: 'PCA temática', Icone: Layers },
        { id: 'modelos', rotulo: 'Modelos', Icone: Sigma, filhos: MODELOS.map(m => ({ id: m, rotulo: NOME_MODELO[m] })) },
      ],
    },
    { titulo: 'Em breve', itens: [{ id: 'anos', rotulo: '2010 × 2022', Icone: Boxes, desabilitado: !temComparacaoAnos, motivo: MOTIVO_ANOS }] },
  ];

  const [titulo, descricao] = TITULOS[filtros.aba];

  return (
    <AppShell
      marca={{ titulo: 'Violência letal urbana', subtitulo: 'Municípios com 100 mil hab. ou mais' }}
      grupos={grupos}
      ativo={filtros.aba}
      subAtivo={filtros.aba === 'modelos' ? filtros.modelo : undefined}
      aoNavegar={(id, filho) => navegar(id as AbaPainel, filho as SubModelo | undefined)}
      titulo={filtros.aba === 'modelos' ? `Modelos · ${NOME_MODELO[filtros.modelo]}` : titulo}
      descricao={descricao}
      rodapeNavegacao={
        <button type="button" onClick={() => setSobreAberto(true)} className="inline-flex items-center gap-1.5 hover:text-texto cursor-pointer">
          <Info className="w-3.5 h-3.5" aria-hidden /> Sobre o estudo e ressalvas
        </button>
      }
      barra={
        <>
          <Seletor
            rotulo="Ano dos dados"
            valor={ano}
            largura="w-24"
            opcoes={(anosModelo.length ? anosModelo : [{ ano }]).map(a => ({ valor: a.ano, rotulo: String(a.ano) }))}
            aoMudar={v => definirFiltros({ ano: v, ajuste: null })}
            desabilitado={!anos.isSuccess}
          />
          <Seletor
            rotulo="Ajuste da PCA"
            valor={ajuste ?? ''}
            largura="w-44"
            opcoes={(anoInfo?.ajustes ?? []).map(a => ({ valor: a, rotulo: a === anoInfo?.ajuste_padrao ? `${a} (padrão)` : a }))}
            aoMudar={v => definirFiltros({ ajuste: v === anoInfo?.ajuste_padrao ? null : v })}
            desabilitado={!anoInfo}
          />
        </>
      }
    >
      {anos.isError ? (
        <MensagemErro texto={mensagemErroApi(anos.error, 'Não foi possível consultar os anos disponíveis.')} />
      ) : (
        <Suspense fallback={<p className="text-sm text-texto-3">Carregando…</p>}>
          {filtros.aba === 'visao-geral' && <AbaVisaoGeral contexto={contexto} aoAbrirSobre={() => setSobreAberto(true)} />}
          {filtros.aba === 'descritivas' && <AbaDescritivas contexto={contexto} />}
          {filtros.aba === 'comparacao' && <AbaComparacao contexto={contexto} />}
          {filtros.aba === 'mapa' && <AbaMapa contexto={contexto} />}
          {filtros.aba === 'pca' && <AbaPCA contexto={contexto} />}
          {filtros.aba === 'modelos' && <AbaModelos contexto={contexto} />}
          {filtros.aba === 'anos' && <p className="text-sm text-texto-3">{MOTIVO_ANOS}</p>}
        </Suspense>
      )}

      <Modal aberto={sobreAberto} aoFechar={() => setSobreAberto(false)} titulo="Sobre o estudo" largura="max-w-2xl">
        <div className="space-y-4 text-sm text-texto-2 leading-relaxed">
          <p>
            Este painel reproduz e estende um estudo sobre mortes violentas intencionais (MVI) nos municípios brasileiros com 100 mil habitantes ou
            mais. Os dados de 2010 estão completos: indicadores socioeconômicos do Censo, a PCA temática que os resume em cinco fatores e os modelos
            (regressão linear, com e sem transformação; regressão multinível por UF e por região; random forest), com todos os testes de validação.
            Quando os dados do Censo de 2022 forem carregados, a mesma pesquisa poderá ser refeita.
          </p>
          <div>
            <h3 className="text-sm font-semibold text-texto mb-2">Ressalvas</h3>
            <ListaRessalvas ressalvas={RESSALVAS_GERAIS} />
          </div>
        </div>
      </Modal>
    </AppShell>
  );
}
