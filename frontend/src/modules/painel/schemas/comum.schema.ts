// Interfaces das respostas da API. Espelham os modelos Pydantic do backend
// (backend/src/novos_fatores_violencia/schemas/) e não podem contradizê-los.

/** Envelope das rotas que devolvem lista (`APIResponse[T]`). */
export interface RespostaLista<T> {
  status: string;
  dados: T[];
}

/** Envelope das rotas que devolvem um objeto. */
export interface RespostaObjeto<T> {
  status: string;
  dados: T;
}

export const FATORES_PCA = [
  'fator_pobreza_desigualdade',
  'fator_infraestrutura',
  'fator_educacao',
  'fator_emprego',
  'fator_populacao',
] as const;
export type FatorPCA = (typeof FATORES_PCA)[number];

export const NOME_FATOR: Record<string, string> = {
  Intercepto: 'Intercepto',
  fator_pobreza_desigualdade: 'Pobreza e Desigualdade',
  fator_infraestrutura: 'Infraestrutura',
  fator_educacao: 'Educação',
  fator_emprego: 'Emprego',
  fator_populacao: 'População',
};

export const nomeFator = (cod: string): string => NOME_FATOR[cod] ?? cod;
