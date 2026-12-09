import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { CircleHelp } from 'lucide-react';
import { GLOSSARIO, type ChaveAjuda } from '../../ajuda/glossario';

const LARGURA = 320;

// (?) ao lado de um teste ou métrica: abre a explicação do glossário (o que é, H₀, como ler).
// Em portal, com posição fixa calculada do botão: não é cortado por tabelas com rolagem.
export function Ajuda({ chave }: { chave: ChaveAjuda }) {
  const entrada = GLOSSARIO[chave];
  const botao = useRef<HTMLButtonElement>(null);
  const [posicao, setPosicao] = useState<{ top: number; left: number } | null>(null);

  useEffect(() => {
    if (!posicao) return;
    const fechar = () => setPosicao(null);
    const tecla = (e: KeyboardEvent) => e.key === 'Escape' && fechar();
    window.addEventListener('scroll', fechar, true);
    window.addEventListener('resize', fechar);
    window.addEventListener('keydown', tecla);
    window.addEventListener('pointerdown', fechar);
    return () => {
      window.removeEventListener('scroll', fechar, true);
      window.removeEventListener('resize', fechar);
      window.removeEventListener('keydown', tecla);
      window.removeEventListener('pointerdown', fechar);
    };
  }, [posicao]);

  const abrir = () => {
    const r = botao.current?.getBoundingClientRect();
    if (!r) return;
    const left = Math.min(Math.max(8, r.left + r.width / 2 - LARGURA / 2), window.innerWidth - LARGURA - 8);
    const abaixo = r.bottom + 8;
    setPosicao({ top: abaixo + 260 > window.innerHeight ? Math.max(8, r.top - 268) : abaixo, left });
  };

  return (
    <>
      <button
        ref={botao}
        type="button"
        aria-label={`O que é ${entrada.titulo}?`}
        aria-expanded={posicao !== null}
        onPointerDown={e => e.stopPropagation()}
        onClick={() => (posicao ? setPosicao(null) : abrir())}
        className="inline-flex align-middle text-texto-3 hover:text-acento cursor-help"
      >
        <CircleHelp className="w-3.5 h-3.5" aria-hidden />
      </button>
      {posicao &&
        createPortal(
          <div
            role="dialog"
            aria-label={entrada.titulo}
            onPointerDown={e => e.stopPropagation()}
            style={{ top: posicao.top, left: posicao.left, width: LARGURA }}
            className="fixed z-[100] rounded-lg border border-borda-forte bg-superficie p-3 text-left text-xs text-texto-2 shadow-xl normal-case tracking-normal font-normal"
          >
            <p className="text-sm font-semibold text-texto mb-1">{entrada.titulo}</p>
            <p className="leading-relaxed">{entrada.oQue}</p>
            {'h0' in entrada && entrada.h0 && (
              <p className="mt-2 leading-relaxed"><span className="font-semibold text-texto">H₀:</span> {entrada.h0}</p>
            )}
            <p className="mt-2 leading-relaxed"><span className="font-semibold text-texto">Como ler:</span> {entrada.comoLer}</p>
          </div>,
          document.body,
        )}
    </>
  );
}
