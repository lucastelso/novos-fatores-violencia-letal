import type { ReactNode } from 'react';
import { Loader2, ShieldAlert } from 'lucide-react';

export function EstadoCarregandoTabela({ classeCor, children }: { classeCor: string; children: ReactNode }) {
  return <div className={`py-12 flex flex-col items-center ${classeCor}`}><Loader2 className="w-8 h-8 animate-spin mb-4" /> {children}</div>;
}

export function EstadoVazioTabela({ children }: { children: ReactNode }) {
  return (
    <div className="py-12 flex flex-col items-center justify-center text-slate-500 text-sm bg-slate-950/50 rounded-lg border border-slate-800/50">
      <ShieldAlert className="w-12 h-12 text-slate-700 mb-3" /> {children}
    </div>
  );
}
