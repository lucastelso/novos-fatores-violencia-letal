import { useState, type ReactNode } from 'react';
import { BarChart3, Maximize2, Palette, Table2 } from 'lucide-react';
import type { ChaveAjuda } from '../../ajuda/glossario';
import { useCoresRegiao } from '../../regioes';
import { Ajuda } from './Ajuda';
import { Modal } from './Modal';

export type AlturaPainel = 'h-[260px]' | 'h-[320px]' | 'h-[380px]' | 'h-[440px]' | 'h-[520px]' | 'h-[640px]';

interface PainelProps {
  titulo: ReactNode;
  subtitulo?: ReactNode;
  ajuda?: ChaveAjuda;
  altura: AlturaPainel;
  /** Mesmos dados em tabela (o tooltip não pode ser o único jeito de ler um valor). */
  tabela?: ReactNode;
  /** Mostra a alternância global de cores por região. */
  regioes?: boolean;
  /** Mostra o botão de ampliar (o conteúdo abre num modal grande). */
  ampliavel?: boolean;
  /** Overlay de carregamento, sobre o conteúdo. */
  sobreposicao?: ReactNode;
  /** Ações extras no cabeçalho. */
  acoes?: ReactNode;
  children: ReactNode;
}

const classeBotao = 'rounded-md p-1.5 text-texto-3 hover:bg-superficie-3 hover:text-texto cursor-pointer';

// Painel de dashboard: cabeçalho com título, ajuda e ações (tabela, cores por região, ampliar)
export function Painel({ titulo, subtitulo, ajuda, altura, tabela, regioes, ampliavel = true, sobreposicao, acoes, children }: PainelProps) {
  const [verTabela, setVerTabela] = useState(false);
  const [ampliado, setAmpliado] = useState(false);
  const coresRegiao = useCoresRegiao();
  const conteudo = verTabela && tabela ? <div className="h-full overflow-auto p-2">{tabela}</div> : children;

  return (
    <section className="rounded-xl border border-borda bg-superficie shadow-sm flex flex-col min-w-0">
      <header className="flex items-start justify-between gap-3 px-4 pt-3 pb-2">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-texto flex items-center gap-1.5">
            {titulo} {ajuda && <Ajuda chave={ajuda} />}
          </h3>
          {subtitulo && <p className="text-xs text-texto-3 mt-0.5 leading-snug">{subtitulo}</p>}
        </div>
        <div className="flex items-center gap-0.5 shrink-0">
          {acoes}
          {regioes && (
            <button
              type="button"
              onClick={coresRegiao.alternar}
              aria-pressed={coresRegiao.ativo}
              title={coresRegiao.ativo ? 'Cor única' : 'Cores por região'}
              className={`${classeBotao} ${coresRegiao.ativo ? 'text-acento bg-acento-suave' : ''}`}
            >
              <Palette className="w-4 h-4" aria-hidden />
            </button>
          )}
          {tabela && (
            <button type="button" onClick={() => setVerTabela(v => !v)} aria-pressed={verTabela} title={verTabela ? 'Ver gráfico' : 'Ver tabela'} className={classeBotao}>
              {verTabela ? <BarChart3 className="w-4 h-4" aria-hidden /> : <Table2 className="w-4 h-4" aria-hidden />}
            </button>
          )}
          {ampliavel && (
            <button type="button" onClick={() => setAmpliado(true)} title="Ampliar" className={classeBotao}>
              <Maximize2 className="w-4 h-4" aria-hidden />
            </button>
          )}
        </div>
      </header>
      <div className={`relative mx-3 mb-3 rounded-lg bg-superficie-2 border border-borda overflow-hidden ${altura}`}>
        {conteudo}
        {sobreposicao}
      </div>
      {ampliavel && (
        <Modal aberto={ampliado} aoFechar={() => setAmpliado(false)} titulo={titulo} largura="max-w-[95vw]">
          {subtitulo && <p className="text-xs text-texto-3 mb-3">{subtitulo}</p>}
          <div className="h-[75vh] rounded-lg bg-superficie-2 border border-borda overflow-hidden">{ampliado && conteudo}</div>
        </Modal>
      )}
    </section>
  );
}
