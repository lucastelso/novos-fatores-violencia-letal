import type { ReactNode } from 'react';
import type { LucideIcon } from 'lucide-react';

interface KpiCardCompactoProps {
  rotulo: ReactNode;
  valor: ReactNode;
  Icone: LucideIcon;
  classeFundoIcone: string;
  classeIcone: string;
  classeValor?: string;
}

export function KpiCardCompacto({ rotulo, valor, Icone, classeFundoIcone, classeIcone, classeValor = 'text-2xl font-bold text-white' }: KpiCardCompactoProps) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg flex items-center justify-between">
      <div><span className="text-slate-400 text-[10px] font-bold uppercase tracking-widest block mb-1">{rotulo}</span><div className={classeValor}>{valor}</div></div>
      <div className={`p-3 ${classeFundoIcone} rounded-xl`}><Icone className={`w-5 h-5 ${classeIcone}`} /></div>
    </div>
  );
}
