// Regiões do Brasil: cor e forma do marcador por região (a forma é a codificação secundária,
// porque 5 cores num scatter não passam na separação para daltonismo entre todos os pares).
import { create } from 'zustand';
import { SERIES } from './charts/temaEcharts';

// Ordem do primeiro dígito do código IBGE (1 = Norte … 5 = Centro-Oeste)
export const REGIOES = ['Norte', 'Nordeste', 'Sudeste', 'Sul', 'Centro-Oeste'] as const;
export type Regiao = (typeof REGIOES)[number];

export const COR_REGIAO: Record<Regiao, string> = {
  Norte: SERIES[0],
  Nordeste: SERIES[1],
  Sudeste: SERIES[2],
  Sul: SERIES[3],
  'Centro-Oeste': SERIES[4],
};

export const SIMBOLO_REGIAO: Record<Regiao, string> = {
  Norte: 'circle',
  Nordeste: 'triangle',
  Sudeste: 'rect',
  Sul: 'diamond',
  'Centro-Oeste': 'pin',
};

const UF_REGIAO: Record<string, Regiao> = {
  AC: 'Norte', AP: 'Norte', AM: 'Norte', PA: 'Norte', RO: 'Norte', RR: 'Norte', TO: 'Norte',
  AL: 'Nordeste', BA: 'Nordeste', CE: 'Nordeste', MA: 'Nordeste', PB: 'Nordeste', PE: 'Nordeste',
  PI: 'Nordeste', RN: 'Nordeste', SE: 'Nordeste',
  ES: 'Sudeste', MG: 'Sudeste', RJ: 'Sudeste', SP: 'Sudeste',
  PR: 'Sul', RS: 'Sul', SC: 'Sul',
  DF: 'Centro-Oeste', GO: 'Centro-Oeste', MS: 'Centro-Oeste', MT: 'Centro-Oeste',
};

/** Região pelo código IBGE do município (o primeiro dígito). */
export const regiaoDoCodigo = (cod: number | null | undefined): Regiao | null =>
  cod ? (REGIOES[Math.floor(cod / 1_000_000) - 1] ?? null) : null;

/** Região de uma sigla de UF, de um rótulo "Município - UF" ou do próprio nome da região. */
export function regiaoDoRotulo(rotulo: string): Regiao | null {
  if ((REGIOES as readonly string[]).includes(rotulo)) return rotulo as Regiao;
  const uf = rotulo.length === 2 ? rotulo : rotulo.slice(-2);
  return UF_REGIAO[uf] ?? null;
}

const CHAVE = 'painel-cores-regiao';

interface EstadoCoresRegiao {
  ativo: boolean;
  alternar: () => void;
}

/** Preferência global (persistida): colorir pontos e caixas pela região. */
export const useCoresRegiao = create<EstadoCoresRegiao>()((set, get) => ({
  ativo: localStorage.getItem(CHAVE) === '1',
  alternar: () => {
    const ativo = !get().ativo;
    localStorage.setItem(CHAVE, ativo ? '1' : '0');
    set({ ativo });
  },
}));
