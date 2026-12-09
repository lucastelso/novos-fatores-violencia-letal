import { useEffect, useRef, type ReactNode } from 'react';
import { X } from 'lucide-react';

interface ModalProps {
  aberto: boolean;
  aoFechar: () => void;
  titulo: ReactNode;
  children: ReactNode;
  largura?: 'max-w-2xl' | 'max-w-4xl' | 'max-w-6xl' | 'max-w-[95vw]';
}

// <dialog> nativo: foco preso no modal, Esc fecha, fundo inerte. Clique fora também fecha.
export function Modal({ aberto, aoFechar, titulo, children, largura = 'max-w-2xl' }: ModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialogo = ref.current;
    if (!dialogo) return;
    if (aberto && !dialogo.open) dialogo.showModal();
    if (!aberto && dialogo.open) dialogo.close();
  }, [aberto]);

  return (
    <dialog
      ref={ref}
      onClose={aoFechar}
      onClick={e => {
        if (e.target === ref.current) aoFechar();
      }}
      className={`m-auto w-full ${largura} rounded-xl border border-borda bg-superficie text-texto shadow-2xl p-0 backdrop:bg-black/50`}
    >
      {aberto && (
        <div className="flex flex-col max-h-[90vh]">
          <header className="flex items-center justify-between gap-4 border-b border-borda px-5 py-3">
            <h2 className="text-base font-semibold">{titulo}</h2>
            <button type="button" onClick={aoFechar} aria-label="Fechar" className="rounded-md p-1 text-texto-2 hover:bg-superficie-3 hover:text-texto cursor-pointer">
              <X className="w-5 h-5" aria-hidden />
            </button>
          </header>
          <div className="overflow-auto px-5 py-4">{children}</div>
        </div>
      )}
    </dialog>
  );
}
