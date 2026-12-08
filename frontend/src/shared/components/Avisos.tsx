import { CircleCheck, Info, TriangleAlert, X } from 'lucide-react';

import { useAvisos } from '../store/avisos';
import type { TipoAviso } from '../store/avisos';

const ICONE = { sucesso: CircleCheck, info: Info, erro: TriangleAlert };
// Classes completas (o Tailwind só gera classes escritas literalmente)
const COR: Record<TipoAviso, string> = {
  sucesso: 'text-emerald-400',
  info: 'text-blue-400',
  erro: 'text-rose-400',
};

// Pilha de avisos no canto inferior direito, lida por leitores de tela (aria-live)
export function Avisos() {
  const avisos = useAvisos((e) => e.avisos);
  const fechar = useAvisos((e) => e.fechar);
  return (
    <div className="fixed bottom-14 right-4 z-[60] flex flex-col gap-2 w-80 max-w-[calc(100vw-2rem)]" aria-live="polite" role="status">
      {avisos.map((aviso) => {
        const Icone = ICONE[aviso.tipo];
        return (
          <div
            key={aviso.id}
            className="flex items-start gap-2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 shadow-lg"
          >
            <Icone className={`w-4 h-4 mt-0.5 shrink-0 ${COR[aviso.tipo]}`} aria-hidden />
            <p className="flex-1">{aviso.texto}</p>
            <button
              type="button"
              onClick={() => fechar(aviso.id)}
              aria-label="Fechar aviso"
              title="Fechar aviso"
              className="text-slate-400 hover:text-white cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
