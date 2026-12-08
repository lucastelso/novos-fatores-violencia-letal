import type { ReactNode } from 'react';

interface HeaderProps {
  tituloNormal: string;
  tituloDestaque: string;
  subtitulo: string;
  corDestaqueTextClass?: 'text-rose-500' | 'text-blue-500' | 'text-amber-500';
  children?: ReactNode; // Lado direito (links, seletor de ano)
}

// Barra superior das páginas. Produto público: sem usuário nem perfil.
// Atenção ao Tailwind: passe SEMPRE a classe inteira (text-rose-500), nunca monte por concatenação.
export function Header({ tituloNormal, tituloDestaque, subtitulo, corDestaqueTextClass = 'text-rose-500', children }: HeaderProps) {
  return (
    <nav className="border-b border-slate-800/50 px-6 py-4 flex flex-wrap gap-4 justify-between items-center backdrop-blur-md bg-slate-950/80 sticky top-0 z-50 shadow-2xl">
      <div>
        <h1 className="text-xl md:text-2xl font-bold text-white tracking-wide uppercase">
          {tituloNormal} <span className={corDestaqueTextClass}>{tituloDestaque}</span>
        </h1>
        <p className="text-xs text-slate-400 uppercase tracking-widest font-semibold mt-1">{subtitulo}</p>
      </div>
      {children && <div className="flex items-center gap-4">{children}</div>}
    </nav>
  );
}
