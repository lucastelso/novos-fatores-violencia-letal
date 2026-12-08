import { Loader2 } from 'lucide-react';

// Overlay que cobre a aba inteira enquanto as queries da aba carregam
export function OverlayCarregandoAba() {
  return (
    <div className="absolute inset-0 bg-slate-950/50 backdrop-blur-sm z-50 flex items-center justify-center rounded-xl">
       <Loader2 className="w-12 h-12 text-yellow-500 animate-spin" />
    </div>
  );
}

interface OverlayCarregandoPainelProps {
  classeSpinner: string;
  z?: 'z-10' | 'z-20';
  arredondamento?: 'rounded-xl' | 'rounded-lg';
}

// Overlay restrito a um painel/gráfico (o pai precisa ser `relative`)
export function OverlayCarregandoPainel({ classeSpinner, z = 'z-10', arredondamento }: OverlayCarregandoPainelProps) {
  return (
    <div className={`absolute inset-0 bg-slate-900/80 ${z} flex justify-center items-center${arredondamento ? ` ${arredondamento}` : ''}`}>
      <Loader2 className={`w-8 h-8 animate-spin ${classeSpinner}`} />
    </div>
  );
}
