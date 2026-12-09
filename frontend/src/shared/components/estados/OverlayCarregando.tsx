import { Loader2 } from 'lucide-react';

interface OverlayCarregandoPainelProps {
  classeSpinner?: string;
}

// Overlay restrito a um painel/gráfico (o pai precisa ser `relative`): esmaece o resultado
// anterior enquanto o novo carrega, sem piscar
export function OverlayCarregandoPainel({ classeSpinner = 'text-acento' }: OverlayCarregandoPainelProps) {
  return (
    <div className="absolute inset-0 z-10 flex items-center justify-center bg-superficie/70 backdrop-blur-[1px]">
      <Loader2 className={`w-7 h-7 animate-spin ${classeSpinner}`} aria-label="Carregando" />
    </div>
  );
}
