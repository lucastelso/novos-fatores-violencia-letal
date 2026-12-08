import type { ReactNode } from 'react';

const CLASSE_CAMPO = 'bg-slate-950 border border-slate-700 rounded-md px-2 py-1.5 text-sm text-white focus:outline-none focus:border-sky-500';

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
  largura?: 'w-28' | 'w-36' | 'w-44' | 'w-56' | 'w-72';
}

/** Seletor rotulado; o valor volta tipado (a opção é procurada na lista, nunca convertida à mão). */
export function Seletor<V extends string | number>({ rotulo, valor, opcoes, aoMudar, desabilitado, largura = 'w-44' }: SeletorProps<V>) {
  return (
    <label className="text-xs text-slate-400 flex flex-col gap-1">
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
}

/** Caixas de marcar; devolve os valores na ordem das opções. */
export function CaixasSelecao<V extends string>({ rotulo, valores, opcoes, aoMudar, minimo = 0 }: CaixasProps<V>) {
  return (
    <fieldset className="text-xs text-slate-400 flex flex-col gap-1">
      <legend className="mb-1">{rotulo}</legend>
      <div className="flex flex-wrap gap-x-3 gap-y-1">
        {opcoes.map(o => {
          const marcada = valores.includes(o.valor);
          const travada = marcada && valores.length <= minimo;
          return (
            <label key={o.valor} className={`flex items-center gap-1.5 ${travada ? 'opacity-60' : 'cursor-pointer'} text-slate-300`}>
              <input
                type="checkbox"
                checked={marcada}
                disabled={travada}
                onChange={() => aoMudar(opcoes.map(x => x.valor).filter(v => (v === o.valor ? !marcada : valores.includes(v))))}
                className="accent-sky-500"
              />
              {o.rotulo}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** Linha de controles de uma aba (filtros num lugar só, acima dos gráficos). */
export function LinhaControles({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap items-end gap-4 bg-slate-900 border border-slate-800 rounded-xl px-4 py-3 mb-6">{children}</div>;
}

/** Mensagem de erro de uma consulta. */
export function MensagemErro({ texto }: { texto: string }) {
  return <p role="alert" className="text-rose-300 bg-rose-950/40 border border-rose-900 rounded-lg px-4 py-3 text-sm">{texto}</p>;
}
