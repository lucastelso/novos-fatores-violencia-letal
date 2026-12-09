// Tema claro/escuro: preferência persistida (localStorage) ou, sem ela, a do sistema.
// A classe vai no <html>: `.dark` liga as variáveis escuras de index.css e o variant `dark:`;
// `.claro` força o claro mesmo com o sistema em escuro.
import { create } from 'zustand';

export type Tema = 'claro' | 'escuro';

const CHAVE = 'painel-tema';

function temaInicial(): Tema {
  const salvo = localStorage.getItem(CHAVE);
  if (salvo === 'claro' || salvo === 'escuro') return salvo;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro';
}

function aplicar(tema: Tema): void {
  const raiz = document.documentElement;
  raiz.classList.toggle('dark', tema === 'escuro');
  raiz.classList.toggle('claro', tema === 'claro');
}

interface EstadoTema {
  tema: Tema;
  alternar: () => void;
}

export const useTema = create<EstadoTema>()((set, get) => {
  const tema = temaInicial();
  aplicar(tema);
  return {
    tema,
    alternar: () => {
      const proximo: Tema = get().tema === 'escuro' ? 'claro' : 'escuro';
      localStorage.setItem(CHAVE, proximo);
      aplicar(proximo);
      set({ tema: proximo });
    },
  };
});
