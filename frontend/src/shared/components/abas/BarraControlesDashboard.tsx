import type { ReactNode } from 'react';
import type { LucideIcon } from 'lucide-react';

// Barra abaixo do header dos dashboards: grupo de abas à esquerda e controles globais à direita
export function BarraControlesDashboard({ abas, children }: { abas: ReactNode; children?: ReactNode }) {
  return (
    <div className="bg-slate-900 border-b border-slate-800 px-6 py-3 flex flex-wrap gap-4 items-center justify-between z-10 shadow-lg">
      <div className="flex flex-wrap gap-1 p-1 bg-slate-950 rounded-lg border border-slate-800" role="tablist">
        {abas}
      </div>
      {children}
    </div>
  );
}

interface BotaoAbaProps {
  ativo: boolean;
  onClick: () => void;
  classeCorAtiva: 'text-rose-500' | 'text-purple-400' | 'text-amber-400' | 'text-sky-400' | 'text-emerald-400' | 'text-slate-200';
  Icone: LucideIcon;
  children: ReactNode;
  /** Aba visível mas indisponível; `motivo` aparece no title. */
  desabilitada?: boolean;
  motivo?: string;
}

export function BotaoAba({ ativo, onClick, classeCorAtiva, Icone, children, desabilitada = false, motivo }: BotaoAbaProps) {
  return (
    <button
      type="button"
      role="tab"
      aria-selected={ativo}
      disabled={desabilitada}
      title={desabilitada ? motivo : undefined}
      onClick={onClick}
      className={`px-3 py-2 text-sm font-bold rounded-md transition-all flex items-center gap-2 ${
        desabilitada ? 'text-slate-700 cursor-not-allowed' : ativo ? `bg-slate-800 ${classeCorAtiva} shadow` : 'text-slate-500 hover:text-slate-300 cursor-pointer'
      }`}
    >
      <Icone className="w-4 h-4" aria-hidden /> {children}
    </button>
  );
}
