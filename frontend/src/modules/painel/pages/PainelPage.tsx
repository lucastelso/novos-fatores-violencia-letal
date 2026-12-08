import { lazy, Suspense } from 'react';
import { BarChart3, BookOpen, Boxes, GitCompare, Layers, Map, Sigma } from 'lucide-react';
import { mensagemErroApi } from '../../../core/api/client';
import { paramEnum, paramInteiro, paramTexto, useParametrosUrl, validarContraCarregados } from '../../../core/hooks/useParametrosUrl';
import { BarraControlesDashboard, BotaoAba } from '../../../shared/components/abas/BarraControlesDashboard';
import { MensagemErro, Seletor } from '../../../shared/components/controles/Controles';
import { Background } from '../../../shared/layouts/Background';
import { Footer } from '../../../shared/layouts/Footer';
import { Header } from '../../../shared/layouts/Header';
import { useAnos } from '../api/consultas';
import type { ContextoPainel } from '../contexto';
import { AbaVisaoGeral } from '../tabs/visao_geral/AbaVisaoGeral';

// Abas com gráficos carregam sob demanda: a visão geral abre sem baixar o ECharts
const AbaDescritivas = lazy(() => import('../tabs/descritivas/AbaDescritivas').then(m => ({ default: m.AbaDescritivas })));
const AbaComparacao = lazy(() => import('../tabs/comparacao/AbaComparacao').then(m => ({ default: m.AbaComparacao })));
const AbaPCA = lazy(() => import('../tabs/pca/AbaPCA').then(m => ({ default: m.AbaPCA })));
const AbaModelos = lazy(() => import('../tabs/modelos/AbaModelos').then(m => ({ default: m.AbaModelos })));

const ABAS = ['visao-geral', 'descritivas', 'comparacao', 'pca', 'modelos', 'mapa', 'anos'] as const;

// Esquema dos parâmetros globais (constante de módulo). Cada aba tem o seu, com chaves próprias.
const ESQUEMA = {
  aba: paramEnum('aba', ABAS, 'visao-geral'),
  ano: paramInteiro('ano', { min: 2000, max: 2030, padrao: 2010 }),
  ajuste: paramTexto('ajuste', { maxComprimento: 50, aparar: false }),
};

const MOTIVO_MAPA =
  'A malha municipal simplificada ainda não foi gerada (exige escolher a ferramenta de simplificação).';
const MOTIVO_ANOS = 'Disponível quando os dados de 2022 (Censo) forem carregados e a PCA de 2022 for gerada.';

export default function PainelPage() {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
  const anos = useAnos();

  // Anos com modelo = anos com algum ajuste da PCA; o da URL vale se existir entre eles
  const anosModelo = (anos.data ?? []).filter(a => a.ajustes.length > 0);
  const anoValidado = validarContraCarregados(filtros.ano, anos.isSuccess, v => anosModelo.some(a => a.ano === v));
  const ano = anoValidado.valor ?? anosModelo.at(-1)?.ano ?? 2010;
  const anoInfo = anos.data?.find(a => a.ano === ano);
  const ajusteValidado = validarContraCarregados(filtros.ajuste, anos.isSuccess, v => anoInfo?.ajustes.includes(v) ?? false);
  const ajuste = ajusteValidado.valor ?? anoInfo?.ajuste_padrao ?? null;

  const contexto: ContextoPainel = {
    ano,
    ajuste,
    anoInfo,
    anosComY: (anos.data ?? []).filter(a => a.tem_y).map(a => a.ano),
  };
  const temComparacaoAnos = anosModelo.length >= 2;
  const irPara = (aba: (typeof ABAS)[number]) => definirFiltros({ aba }, { historico: 'empilhar' });

  return (
    <div className="relative min-h-screen flex flex-col bg-slate-950 text-white overflow-x-hidden">
      <Background />
      <Header tituloNormal="Fatores da" tituloDestaque="violência letal urbana" subtitulo="Municípios brasileiros com 100 mil habitantes ou mais">
        <Seletor
          rotulo="Ano dos dados"
          valor={ano}
          largura="w-28"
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
      </Header>

      <BarraControlesDashboard
        abas={
          <>
            <BotaoAba ativo={filtros.aba === 'visao-geral'} onClick={() => irPara('visao-geral')} classeCorAtiva="text-slate-200" Icone={BookOpen}>Visão geral</BotaoAba>
            <BotaoAba ativo={filtros.aba === 'descritivas'} onClick={() => irPara('descritivas')} classeCorAtiva="text-sky-400" Icone={BarChart3}>Descritivas</BotaoAba>
            <BotaoAba ativo={filtros.aba === 'comparacao'} onClick={() => irPara('comparacao')} classeCorAtiva="text-emerald-400" Icone={GitCompare}>Comparação</BotaoAba>
            <BotaoAba ativo={filtros.aba === 'pca'} onClick={() => irPara('pca')} classeCorAtiva="text-purple-400" Icone={Layers}>PCA</BotaoAba>
            <BotaoAba ativo={filtros.aba === 'modelos'} onClick={() => irPara('modelos')} classeCorAtiva="text-amber-400" Icone={Sigma}>Modelos</BotaoAba>
            <BotaoAba ativo={false} onClick={() => irPara('mapa')} classeCorAtiva="text-sky-400" Icone={Map} desabilitada motivo={MOTIVO_MAPA}>Mapa</BotaoAba>
            <BotaoAba ativo={filtros.aba === 'anos'} onClick={() => irPara('anos')} classeCorAtiva="text-rose-500" Icone={Boxes} desabilitada={!temComparacaoAnos} motivo={MOTIVO_ANOS}>2010 × 2022</BotaoAba>
          </>
        }
      />

      <main className="relative flex-1 max-w-7xl w-full mx-auto p-6">
        {anos.isError ? (
          <MensagemErro texto={mensagemErroApi(anos.error, 'Não foi possível consultar os anos disponíveis.')} />
        ) : (
          <Suspense fallback={<p className="text-sm text-slate-500">Carregando…</p>}>
            {filtros.aba === 'visao-geral' && <AbaVisaoGeral contexto={contexto} />}
            {filtros.aba === 'descritivas' && <AbaDescritivas contexto={contexto} />}
            {filtros.aba === 'comparacao' && <AbaComparacao contexto={contexto} />}
            {filtros.aba === 'pca' && <AbaPCA contexto={contexto} />}
            {filtros.aba === 'modelos' && <AbaModelos contexto={contexto} />}
            {(filtros.aba === 'mapa' || (filtros.aba === 'anos' && !temComparacaoAnos)) && (
              <p className="text-slate-400 text-sm">{filtros.aba === 'mapa' ? MOTIVO_MAPA : MOTIVO_ANOS}</p>
            )}
          </Suspense>
        )}
      </main>

      <Footer />
    </div>
  );
}
