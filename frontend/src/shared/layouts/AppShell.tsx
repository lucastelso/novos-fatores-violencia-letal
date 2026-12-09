import { useState, type ReactNode } from 'react';
import { ChevronsLeft, ChevronsRight, Menu, Moon, Sun, X, type LucideIcon } from 'lucide-react';
import { useTema } from '../tema/tema';

export interface ItemNavegacao {
  id: string;
  rotulo: string;
  Icone: LucideIcon;
  desabilitado?: boolean;
  motivo?: string;
  filhos?: { id: string; rotulo: string }[];
}

export interface GrupoNavegacao {
  titulo: string;
  itens: ItemNavegacao[];
}

interface AppShellProps {
  marca: { titulo: string; subtitulo: string };
  grupos: GrupoNavegacao[];
  ativo: string;
  subAtivo?: string;
  aoNavegar: (id: string, filho?: string) => void;
  titulo: string;
  descricao?: ReactNode;
  /** Filtros globais e ações (lado direito da barra superior). */
  barra?: ReactNode;
  rodapeNavegacao?: ReactNode;
  children: ReactNode;
}

const CHAVE_RECOLHIDA = 'painel-navegacao-recolhida';

// Estrutura de dashboard: navegação lateral (recolhível; gaveta no celular), barra superior com
// título, filtros globais e tema, e o conteúdo em largura total.
export function AppShell({ marca, grupos, ativo, subAtivo, aoNavegar, titulo, descricao, barra, rodapeNavegacao, children }: AppShellProps) {
  const [recolhida, setRecolhida] = useState(() => localStorage.getItem(CHAVE_RECOLHIDA) === '1');
  const [gaveta, setGaveta] = useState(false);
  const { tema, alternar } = useTema();

  const alternarRecolhida = () => {
    localStorage.setItem(CHAVE_RECOLHIDA, recolhida ? '0' : '1');
    setRecolhida(!recolhida);
  };

  const navegacao = (compacta: boolean) => (
    <nav className="flex flex-col h-full" aria-label="Seções do painel">
      <div className={`flex items-center gap-3 px-4 h-14 border-b border-borda shrink-0 ${compacta ? 'justify-center px-2' : ''}`}>
        <div className="h-8 w-8 rounded-lg bg-acento text-superficie grid place-items-center text-sm font-bold shrink-0" aria-hidden>MVI</div>
        {!compacta && (
          <div className="min-w-0">
            <p className="text-sm font-semibold text-texto leading-tight truncate">{marca.titulo}</p>
            <p className="text-[11px] text-texto-3 leading-tight truncate">{marca.subtitulo}</p>
          </div>
        )}
      </div>
      <div className="flex-1 overflow-y-auto py-3">
        {grupos.map(grupo => (
          <div key={grupo.titulo} className="mb-3">
            {!compacta && <p className="px-4 pb-1 text-[10px] font-semibold uppercase tracking-wider text-texto-3">{grupo.titulo}</p>}
            <ul className="space-y-0.5 px-2">
              {grupo.itens.map(item => {
                const selecionado = item.id === ativo;
                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      disabled={item.desabilitado}
                      title={item.desabilitado ? item.motivo : compacta ? item.rotulo : undefined}
                      aria-current={selecionado ? 'page' : undefined}
                      onClick={() => {
                        aoNavegar(item.id);
                        setGaveta(false);
                      }}
                      className={`w-full flex items-center gap-3 rounded-md px-2.5 h-9 text-sm transition-colors ${compacta ? 'justify-center' : ''} ${
                        item.desabilitado
                          ? 'text-texto-3/50 cursor-not-allowed'
                          : selecionado
                            ? 'bg-acento-suave text-acento font-medium'
                            : 'text-texto-2 hover:bg-superficie-3 hover:text-texto cursor-pointer'
                      }`}
                    >
                      <item.Icone className="w-4 h-4 shrink-0" aria-hidden />
                      {!compacta && <span className="truncate">{item.rotulo}</span>}
                    </button>
                    {!compacta && selecionado && item.filhos && (
                      <ul className="mt-0.5 mb-1 ml-5 border-l border-borda pl-2 space-y-0.5">
                        {item.filhos.map(filho => (
                          <li key={filho.id}>
                            <button
                              type="button"
                              aria-current={filho.id === subAtivo ? 'page' : undefined}
                              onClick={() => {
                                aoNavegar(item.id, filho.id);
                                setGaveta(false);
                              }}
                              className={`w-full text-left rounded-md px-2 h-8 text-[13px] cursor-pointer ${filho.id === subAtivo ? 'text-acento font-medium' : 'text-texto-2 hover:text-texto hover:bg-superficie-3'}`}
                            >
                              {filho.rotulo}
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </div>
      {!compacta && rodapeNavegacao && <div className="border-t border-borda p-3 text-[11px] text-texto-3">{rodapeNavegacao}</div>}
      <button
        type="button"
        onClick={alternarRecolhida}
        className="hidden lg:flex items-center justify-center gap-2 h-10 border-t border-borda text-xs text-texto-3 hover:text-texto hover:bg-superficie-3 cursor-pointer"
      >
        {compacta ? <ChevronsRight className="w-4 h-4" aria-label="Expandir navegação" /> : <><ChevronsLeft className="w-4 h-4" aria-hidden /> Recolher</>}
      </button>
    </nav>
  );

  return (
    <div className="min-h-screen bg-fundo text-texto">
      {/* Navegação fixa (telas largas) */}
      <aside className={`hidden lg:block fixed inset-y-0 left-0 z-30 border-r border-borda bg-superficie transition-[width] ${recolhida ? 'w-16' : 'w-60'}`}>
        {navegacao(recolhida)}
      </aside>
      {/* Gaveta (telas estreitas) */}
      {gaveta && (
        <div className="lg:hidden fixed inset-0 z-40">
          <button type="button" aria-label="Fechar navegação" className="absolute inset-0 bg-black/40" onClick={() => setGaveta(false)} />
          <aside className="absolute inset-y-0 left-0 w-64 border-r border-borda bg-superficie shadow-xl">
            <button type="button" aria-label="Fechar" onClick={() => setGaveta(false)} className="absolute right-2 top-3 p-1.5 rounded-md text-texto-2 hover:bg-superficie-3">
              <X className="w-5 h-5" aria-hidden />
            </button>
            {navegacao(false)}
          </aside>
        </div>
      )}

      <div className={`flex min-h-screen flex-col transition-[padding] ${recolhida ? 'lg:pl-16' : 'lg:pl-60'}`}>
        <header className="sticky top-0 z-20 flex flex-wrap items-center gap-3 border-b border-borda bg-superficie/90 px-4 lg:px-6 py-2 backdrop-blur">
          <button type="button" aria-label="Abrir navegação" onClick={() => setGaveta(true)} className="lg:hidden p-1.5 rounded-md text-texto-2 hover:bg-superficie-3">
            <Menu className="w-5 h-5" aria-hidden />
          </button>
          <div className="min-w-0 flex-1">
            <h1 className="text-base font-semibold text-texto truncate">{titulo}</h1>
            {descricao && <p className="text-xs text-texto-3 truncate">{descricao}</p>}
          </div>
          <div className="flex flex-wrap items-end gap-3">
            {barra}
            <button
              type="button"
              onClick={alternar}
              aria-label={tema === 'escuro' ? 'Usar tema claro' : 'Usar tema escuro'}
              title={tema === 'escuro' ? 'Tema claro' : 'Tema escuro'}
              className="h-9 w-9 grid place-items-center rounded-md border border-borda-forte text-texto-2 hover:bg-superficie-3 hover:text-texto cursor-pointer"
            >
              {tema === 'escuro' ? <Sun className="w-4 h-4" aria-hidden /> : <Moon className="w-4 h-4" aria-hidden />}
            </button>
          </div>
        </header>
        <main className="flex-1 px-4 lg:px-6 py-5">{children}</main>
        <footer className="border-t border-borda px-4 lg:px-6 py-4 text-[11px] text-texto-3">
          Replicação e extensão do TCC “Fatores socioeconômicos da violência letal urbana” (Data Science &amp; Analytics, USP/ESALQ, 2025). Dados:
          IBGE (Censo 2010 e malha municipal), IPEA (Atlas da Violência), DATASUS. Resultados de associação entre municípios: não autorizam leitura
          causal nem inferência sobre indivíduos.
        </footer>
      </div>
    </div>
  );
}
