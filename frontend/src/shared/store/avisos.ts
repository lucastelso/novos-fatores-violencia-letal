import { create } from 'zustand';

// Avisos curtos ("toast") com zustand: "Salvo", "+12 itens importados", erros de ação.
// Somem sozinhos; nada vai para o armazenamento. Renderizados por <Avisos /> (montar uma vez
// no layout da página). Chame de qualquer lugar, inclusive fora de componentes:
//
//   avisar('Registro salvo', 'sucesso');

export type TipoAviso = 'sucesso' | 'info' | 'erro';

export interface Aviso {
  id: number;
  texto: string;
  tipo: TipoAviso;
}

interface EstadoAvisos {
  avisos: Aviso[];
  fechar: (id: number) => void;
}

const DURACAO_MS = 5000;
const MAXIMO = 4;
let proximoId = 1;

export const useAvisos = create<EstadoAvisos>()((set, get) => ({
  avisos: [],
  fechar: (id) => set({ avisos: get().avisos.filter((a) => a.id !== id) }),
}));

export function avisar(texto: string, tipo: TipoAviso = 'info'): void {
  const id = proximoId++;
  useAvisos.setState((estado) => ({ avisos: [...estado.avisos, { id, texto, tipo }].slice(-MAXIMO) }));
  window.setTimeout(() => useAvisos.getState().fechar(id), DURACAO_MS);
}
