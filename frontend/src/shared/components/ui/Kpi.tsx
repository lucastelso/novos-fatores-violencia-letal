import type { ReactNode } from 'react';
import type { ChaveAjuda } from '../../ajuda/glossario';
import { Ajuda } from './Ajuda';

export interface ItemKpi {
  rotulo: string;
  valor: ReactNode;
  nota?: ReactNode;
  ajuda?: ChaveAjuda;
  /** Destaque para o número principal da tela. */
  destaque?: boolean;
}

// Linha de indicadores: rótulo pequeno, valor grande (sem tabular-nums), nota opcional
export function GradeKpi({ itens, colunas = 'lg:grid-cols-4' }: { itens: ItemKpi[]; colunas?: 'lg:grid-cols-3' | 'lg:grid-cols-4' | 'lg:grid-cols-6' }) {
  return (
    <dl className={`grid grid-cols-2 sm:grid-cols-3 ${colunas} gap-3`}>
      {itens.map(item => (
        <div key={item.rotulo} className={`rounded-xl border px-4 py-3 ${item.destaque ? 'border-acento/40 bg-acento-suave' : 'border-borda bg-superficie'}`}>
          <dt className="text-[11px] font-medium text-texto-3 flex items-center gap-1">
            {item.rotulo} {item.ajuda && <Ajuda chave={item.ajuda} />}
          </dt>
          <dd className="text-xl font-semibold text-texto mt-0.5">{item.valor}</dd>
          {item.nota && <dd className="text-[11px] text-texto-3 mt-0.5">{item.nota}</dd>}
        </div>
      ))}
    </dl>
  );
}
