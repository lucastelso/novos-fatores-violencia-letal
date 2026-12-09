import { useState, type ReactNode } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import { Modal } from '../ui/Modal';

const CLASSE_CAMPO =
  'h-9 rounded-md border border-borda-forte bg-superficie px-2 text-sm text-texto focus:outline-none focus:ring-2 focus:ring-acento/40 focus:border-acento disabled:opacity-50';

interface Opcao<V extends string | number> {
  valor: V;
  rotulo: string;
}

interface SeletorProps<V extends string | number> {
  rotulo: string;
  valor: V;
  opcoes: readonly Opcao<V>[];
  aoMudar: (valor: V) => void;
  desabilitado?: boolean;
  largura?: 'w-24' | 'w-28' | 'w-36' | 'w-44' | 'w-56' | 'w-72' | 'w-full';
}

/** Seletor rotulado; o valor volta tipado (a opção é procurada na lista, nunca convertida à mão). */
export function Seletor<V extends string | number>({ rotulo, valor, opcoes, aoMudar, desabilitado, largura = 'w-44' }: SeletorProps<V>) {
  return (
    <label className="flex flex-col gap-1 text-[11px] font-medium text-texto-3">
      {rotulo}
      <select
        className={`${CLASSE_CAMPO} ${largura}`}
        value={String(valor)}
        disabled={desabilitado}
        onChange={e => {
          const escolhida = opcoes.find(o => String(o.valor) === e.target.value);
          if (escolhida) aoMudar(escolhida.valor);
        }}
      >
        {opcoes.map(o => (
          <option key={String(o.valor)} value={String(o.valor)}>{o.rotulo}</option>
        ))}
      </select>
    </label>
  );
}

interface CaixasProps<V extends string> {
  rotulo: string;
  valores: readonly V[];
  opcoes: readonly Opcao<V>[];
  aoMudar: (valores: V[]) => void;
  /** Mínimo de marcadas (a última não desmarca). */
  minimo?: number;
  colunas?: 'flex' | 'grid-2' | 'grid-3';
}

/** Caixas de marcar; devolve os valores na ordem das opções. */
export function CaixasSelecao<V extends string>({ rotulo, valores, opcoes, aoMudar, minimo = 0, colunas = 'flex' }: CaixasProps<V>) {
  const layout = colunas === 'flex' ? 'flex flex-wrap gap-x-4 gap-y-1.5' : colunas === 'grid-2' ? 'grid sm:grid-cols-2 gap-x-4 gap-y-1.5' : 'grid sm:grid-cols-3 gap-x-4 gap-y-1.5';
  return (
    <fieldset className="flex flex-col gap-1.5 text-[11px] font-medium text-texto-3">
      <legend className="mb-1">{rotulo}</legend>
      <div className={layout}>
        {opcoes.map(o => {
          const marcada = valores.includes(o.valor);
          const travada = marcada && valores.length <= minimo;
          return (
            <label key={o.valor} className={`flex items-center gap-2 text-sm text-texto ${travada ? 'opacity-60' : 'cursor-pointer'}`}>
              <input
                type="checkbox"
                checked={marcada}
                disabled={travada}
                onChange={() => aoMudar(opcoes.map(x => x.valor).filter(v => (v === o.valor ? !marcada : valores.includes(v))))}
                className="h-4 w-4 accent-[var(--acento)]"
              />
              {o.rotulo}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** Interruptor liga/desliga com rótulo. */
export function Interruptor({ rotulo, ligado, aoMudar }: { rotulo: string; ligado: boolean; aoMudar: (v: boolean) => void }) {
  return (
    <label className="flex flex-col gap-1 text-[11px] font-medium text-texto-3">
      {rotulo}
      <button
        type="button"
        role="switch"
        aria-checked={ligado}
        onClick={() => aoMudar(!ligado)}
        className={`relative h-9 w-16 rounded-full border transition-colors cursor-pointer ${ligado ? 'bg-acento border-acento' : 'bg-superficie-3 border-borda-forte'}`}
      >
        <span className={`absolute top-1 h-6 w-6 rounded-full bg-white shadow transition-all ${ligado ? 'left-8' : 'left-1'}`} />
      </button>
    </label>
  );
}

/**
 * Barra de filtros de uma tela: os controles principais à vista e, se houver, as opções
 * avançadas num modal (o que não precisa ficar exposto o tempo todo).
 */
export function BarraFiltros({ children, avancado, tituloAvancado = 'Opções avançadas' }: { children: ReactNode; avancado?: ReactNode; tituloAvancado?: string }) {
  const [aberto, setAberto] = useState(false);
  return (
    <div className="flex flex-wrap items-end gap-4 rounded-xl border border-borda bg-superficie px-4 py-3 shadow-sm">
      {children}
      {avancado && (
        <>
          <button type="button" onClick={() => setAberto(true)} className="ml-auto h-9 inline-flex items-center gap-2 rounded-md border border-borda-forte px-3 text-sm text-texto-2 hover:bg-superficie-3 hover:text-texto cursor-pointer">
            <SlidersHorizontal className="w-4 h-4" aria-hidden /> {tituloAvancado}
          </button>
          <Modal aberto={aberto} aoFechar={() => setAberto(false)} titulo={tituloAvancado}>
            <div className="flex flex-col gap-5">{avancado}</div>
          </Modal>
        </>
      )}
    </div>
  );
}

/** Botão secundário (abre detalhes, modais). */
export function BotaoSecundario({ children, aoClicar, Icone }: { children: ReactNode; aoClicar: () => void; Icone?: React.ComponentType<{ className?: string }> }) {
  return (
    <button type="button" onClick={aoClicar} className="h-8 inline-flex items-center gap-1.5 rounded-md border border-borda-forte px-3 text-xs font-medium text-texto-2 hover:bg-superficie-3 hover:text-texto cursor-pointer">
      {Icone && <Icone className="w-3.5 h-3.5" />} {children}
    </button>
  );
}

/** Mensagem de erro de uma consulta. */
export function MensagemErro({ texto }: { texto: string }) {
  return <p role="alert" className="rounded-lg border border-erro/40 bg-erro-suave px-4 py-3 text-sm text-erro">{texto}</p>;
}

/** Aviso (não é erro). */
export function Aviso({ children }: { children: ReactNode }) {
  return <div className="rounded-lg border border-alerta/40 bg-alerta-suave px-4 py-3 text-sm text-texto-2">{children}</div>;
}
