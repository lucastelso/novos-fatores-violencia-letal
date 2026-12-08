// GET /meta/anos e GET /pca/* (schemas/schema_pca.py)

export interface AnoDisponivel {
  ano: number;
  n_indicadores: number;
  tem_y: boolean;
  ajustes: string[];
  ajuste_padrao: string | null;
}

export interface AjustePCA {
  cod_ajuste: string;
  ano_dados: number;
  origem: string;
  ajuste_base: string | null;
  especificacao: string;
  pop_minima: number;
  n_amostra: number;
  eh_padrao: boolean;
  versao_sklearn: string | null;
  descricao: string | null;
  criado_em: string;
}

export interface FatorAjuste {
  cod_fator: string;
  nome_fator: string;
  autovalor: number;
  variancia_explicada: number;
  sinal_invertido: boolean;
}

export interface CargaAjuste {
  cod_fator: string;
  cod_indicador: string;
  nome_indicador: string;
  coeficiente: number;
  carga_fatorial: number;
  media: number;
  desvio: number;
}

export interface DetalheAjuste {
  ajuste: AjustePCA;
  fatores: FatorAjuste[];
  cargas: CargaAjuste[];
}

export interface VifVariavel {
  variavel: string;
  vif: number | null; // null = infinito
  vif_sem_constante: number | null;
}

export interface VifFator {
  fator: string;
  vif: number | null;
}

export interface DiagnosticoAjuste {
  n: number;
  vif_bruto: VifVariavel[];
  vif_fatores: VifFator[];
  variaveis: string[];
  correlacao_bruta: number[][];
  fatores: string[];
  correlacao_fatores: number[][];
}
