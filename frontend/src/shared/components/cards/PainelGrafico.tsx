import { useState, type ReactNode } from 'react';
import { BarChart3, Table2, type LucideIcon } from 'lucide-react';

interface PainelGraficoProps {
  Icone: LucideIcon;
  classeIcone: string;
  titulo: ReactNode;
  /** Linha de contexto sob o título (ex.: amostra, escala de ŷ). */
  subtitulo?: ReactNode;
  altura: '640px' | '480px' | '420px' | '360px' | '300px';
  /** Visão em tabela dos mesmos dados (o tooltip não pode ser o único jeito de ler um valor). */
  tabela?: ReactNode;
  /** Overlay de carregamento, desenhado sobre o gráfico. */
  sobreposicao?: ReactNode;
  children: ReactNode; // gráfico (ou estado vazio)
}

export function PainelGrafico({ Icone, classeIcone, titulo, subtitulo, altura, tabela, sobreposicao, children }: PainelGraficoProps) {
  const [verTabela, setVerTabela] = useState(false);
  return (
    <section className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-lg relative flex flex-col min-w-0">
      <header className="flex items-start justify-between gap-3 mb-3">
        <div className="min-w-0">
          <h3 className="text-white font-bold flex items-center uppercase tracking-wider text-sm">
            <Icone className={`w-5 h-5 mr-2 shrink-0 ${classeIcone}`} aria-hidden /> {titulo}
          </h3>
          {subtitulo && <p className="text-xs text-slate-400 mt-1">{subtitulo}</p>}
        </div>
        {tabela && (
          <button
            type="button"
            onClick={() => setVerTabela(v => !v)}
            className="shrink-0 text-xs text-slate-300 border border-slate-700 rounded-md px-2 py-1 hover:bg-slate-800 flex items-center gap-1 cursor-pointer"
            aria-pressed={verTabela}
          >
            {verTabela ? <BarChart3 className="w-3.5 h-3.5" aria-hidden /> : <Table2 className="w-3.5 h-3.5" aria-hidden />}
            {verTabela ? 'Gráfico' : 'Tabela'}
          </button>
        )}
      </header>
      <div className="w-full relative bg-slate-950 rounded-lg border border-slate-800 overflow-auto" style={{ height: altura }}>
        {verTabela && tabela ? tabela : children}
        {sobreposicao}
      </div>
    </section>
  );
}
