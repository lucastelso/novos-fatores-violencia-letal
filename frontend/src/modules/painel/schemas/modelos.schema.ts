// POST /ml/* (schemas/schema_ml.py, schema_multinivel.py, schema_rf.py)
import type { FatorPCA } from './comum.schema';

export type Transformacao = 'boxcox' | 'log10' | 'ln' | 'nenhuma';
export type TipoCovariancia = 'nonrobust' | 'HC0' | 'HC1' | 'HC2' | 'HC3';
export type TesteNormalidade = 'shapiro-wilk' | 'shapiro-francia' | 'nenhum';

// ---------------------------------------------------------------- peças comuns

export interface TesteEstatistico {
  estatistica: number;
  p_valor: number;
}

export interface TesteHeterocedasticidade extends TesteEstatistico {
  teste: string;
}

export interface PesosEspaciais {
  tipo: 'knn';
  k: number;
  n: number;
  padronizacao: 'linha';
  distancia_vizinho_km: { mediana: number; maxima: number };
  componentes_conexas: number;
}

export interface TesteMoran {
  estatistica_i: number;
  esperado: number;
  variancia: number | null;
  z: number | null;
  p_valor_normal: number | null;
  z_permutacao: number | null;
  p_valor_permutacao: number;
  n_permutacoes: number;
  semente: number;
  inferencia: 'analitica' | 'permutacao';
}

export interface AutocorrelacaoEspacial {
  pesos: PesosEspaciais;
  residuos: TesteMoran;
  y: TesteMoran;
}

export interface MetricasEscalaTaxa {
  mse: number;
  rmse: number;
  mae: number;
  r_quadrado: number;
  corr_quadrado: number;
}

export interface EfeitoMarginal {
  ame: number | null;
  erro_padrao: number | null;
  ic_95: (number | null)[];
}

export interface PontoResiduo {
  unidade: string;
  ajustado: number;
  residuo: number;
}

export interface PontoObservadoPrevisto {
  cod_ibge: number | null;
  unidade: string;
  observado: number;
  previsto: number;
}

export interface PontoQQ {
  quantil_teorico: number;
  residuo_observado: number;
}

export interface ResumoFolds {
  media: number;
  dp: number;
}

export interface MetricasFolds {
  rmse: ResumoFolds;
  mae: ResumoFolds;
  r_quadrado: ResumoFolds;
}

export interface ParticoesCV {
  n: number;
  n_folds: number;
  n_repeticoes: number;
  semente: number;
}

// ---------------------------------------------------------------- OLS

export interface PayloadOLS {
  ano_referencia: number;
  features_x: FatorPCA[];
  transformation: Transformacao;
  cov_type: TipoCovariancia;
  test_norm: TesteNormalidade;
  ajuste_pca: string | null;
  k_vizinhos: number;
}

export interface ResultadoOLS {
  metadados: {
    ajuste_pca: string | null;
    transformacao_y: string;
    lambda_boxcox: number | null;
    covariancia_tipo: string;
    n_observacoes: number;
    graus_liberdade_residuos: number;
  };
  qualidade_ajuste: {
    r_quadrado: number;
    r_quadrado_ajustado: number;
    f_estatistica: number | null;
    f_p_valor: number | null;
    log_verossimilhanca: number;
    aic: number;
    bic: number;
    escala_taxa: MetricasEscalaTaxa;
  };
  parametros: {
    coeficientes: Record<string, number>;
    erros_padrao: Record<string, number>;
    p_valores: Record<string, number>;
    ic_95: Record<string, number[]>;
    efeito_marginal_medio: Record<string, EfeitoMarginal>;
    replicacao_tcc: Record<string, number | null>;
  };
  diagnosticos: {
    normalidade: Record<string, TesteEstatistico>;
    heterocedasticidade: TesteHeterocedasticidade;
    vif: Record<string, number>;
    autocorrelacao_espacial: AutocorrelacaoEspacial | null;
  };
  vetores_plot: {
    dispersao_residuos: PontoResiduo[];
    observado_previsto: PontoObservadoPrevisto[];
    qq_plot: PontoQQ[];
  };
  ressalvas: string[];
}

// ---------------------------------------------------------------- multinível

export type GrupoMultinivel = 'uf' | 'regiao' | 'regiao_uf';

export interface PayloadMultinivel {
  ano_referencia: number;
  features_x: FatorPCA[];
  efeitos_aleatorios: FatorPCA[];
  grupo: GrupoMultinivel;
  transformation: Transformacao;
  reml: boolean;
  test_norm: TesteNormalidade;
  ajuste_pca: string | null;
  k_vizinhos: number;
}

export interface ICC {
  tau00: number;
  sigma2: number;
  total: number;
  /** Mesmo grupo (com 3 níveis, inclui a variância da região). */
  icc: number;
  tau00_superior: number | null;
  /** Mesma região, UFs diferentes (3 níveis). */
  icc_superior: number | null;
}

export interface ComponentesVariancia {
  termos: string[];
  covariancia: number[][];
  desvios_padrao: number[];
  correlacoes: (number | null)[][];
  variancia_residual: number;
}

export interface EfeitoGrupo {
  grupo: string;
  n_municipios: number;
  efeitos: Record<string, EfeitoAleatorio>;
}

export interface EfeitoAleatorio {
  blup: number;
  erro_padrao_condicional: number;
  ic_95: number[];
}

export interface PontoMultinivel extends PontoObservadoPrevisto {
  grupo: string;
  previsto_marginal: number;
}

export interface MetricasForaMultinivel {
  folds: MetricasFolds;
  oof: MetricasEscalaTaxa;
}

export interface ResultadoMultinivel {
  metadados: {
    ano: number;
    ajuste_pca: string;
    grupo: GrupoMultinivel;
    /** 2, ou 3 com as regiões acima das UFs. */
    niveis: number;
    transformacao_y: string;
    lambda_boxcox: number | null;
    metodo: 'REML' | 'ML';
    n_observacoes: number;
    n_grupos: number;
    n_grupos_superior: number | null;
    tamanho_grupos: { minimo: number; mediana: number; maximo: number };
    efeitos_aleatorios: string[];
    convergencia: string;
    ajuste_singular: boolean;
    n_avaliacoes: number;
    versoes: Record<string, string>;
  };
  qualidade_ajuste: {
    log_verossimilhanca: number;
    criterio: 'REML' | 'ML';
    aic: number | null;
    bic: number | null;
    r2_nakagawa: {
      marginal: number;
      condicional: number;
      variancia_fixa: number;
      variancia_aleatoria: number;
      variancia_residual: number;
    };
    icc: { nulo: ICC; final: ICC };
    escala_taxa: { condicional: MetricasEscalaTaxa; marginal: MetricasEscalaTaxa };
  };
  parametros: {
    coeficientes: Record<string, number>;
    erros_padrao: Record<string, number>;
    p_valores: Record<string, number>;
    ic_95: Record<string, number[]>;
    efeito_marginal_medio: Record<string, EfeitoMarginal>;
    replicacao_tcc: Record<string, number | null>;
    componentes_variancia: ComponentesVariancia;
    componentes_variancia_superior: ComponentesVariancia | null;
  };
  diagnosticos: {
    normalidade_nivel1: Record<string, TesteEstatistico>;
    normalidade_nivel2: Record<string, Record<string, TesteEstatistico>>;
    normalidade_nivel3: Record<string, Record<string, TesteEstatistico>> | null;
    heterocedasticidade: TesteHeterocedasticidade;
    vif: Record<string, number>;
    autocorrelacao_espacial: (AutocorrelacaoEspacial & { residuos_marginais: TesteMoran }) | null;
  };
  efeitos_grupo: EfeitoGrupo[];
  efeitos_grupo_superior: EfeitoGrupo[] | null;
  vetores_plot: {
    observado_previsto: PontoMultinivel[];
    dispersao_residuos: PontoResiduo[];
    qq_plot: PontoQQ[];
  };
  fora_amostra: {
    particoes: ParticoesCV;
    fracao_teste_sem_grupo_no_treino: number;
    condicional: MetricasForaMultinivel;
    marginal: MetricasForaMultinivel;
    observado_previsto: PontoObservadoPrevisto[];
  } | null;
  ressalvas: string[];
}

// ---------------------------------------------------------------- random forest

export type OrigemHiperparametros = 'tcc' | 'otimizado' | 'manual';

export interface PayloadRF {
  ano_referencia: number;
  ajuste_pca: string | null;
  hiperparametros: OrigemHiperparametros;
  k_vizinhos: number;
}

export interface PontoParticaoTCC extends PontoObservadoPrevisto {
  conjunto: 'treino' | 'teste';
}

export interface ResultadoRF {
  metadados: {
    ano: number;
    ajuste_pca: string;
    especificacao: string;
    n: number;
    origem_hiperparametros: string;
    cod_otimizacao: string | null;
    hiperparametros: Record<string, unknown>;
    versao_sklearn: string;
  };
  particao_tcc: {
    n_treino: number;
    n_teste: number;
    r_quadrado_treino: number;
    teste: MetricasEscalaTaxa;
    observado_previsto: PontoParticaoTCC[];
  };
  dentro_amostra: MetricasEscalaTaxa;
  fora_amostra: {
    folds: MetricasFolds;
    oof: MetricasEscalaTaxa;
    observado_previsto: PontoObservadoPrevisto[];
    autocorrelacao_espacial: AutocorrelacaoEspacial | null;
  };
  importancias: {
    fator: string;
    impureza: number;
    impureza_particao_tcc: number;
    permutacao: number;
    permutacao_dp: number;
  }[];
  dependencia_parcial: { fator: string; grade: number[]; media: number[] }[];
  validacao_temporal: {
    ano: number;
    n: number;
    r_quadrado_particao_tcc: number;
    r_quadrado_modelo_completo: number;
  }[];
  ressalvas: string[];
}

// ---------------------------------------------------------------- comparação (CV comum)

export type EspecificacaoPCA = 'tcc' | 'taxa_pea';
export type ModeloComparado = 'rlm' | 'log_rlm' | 'rlm_bc' | 'rf_tcc' | 'rlmm_bc' | 'rlmm_bc_intercepto';

export interface PayloadComparacao {
  ano_referencia: number;
  pop_minima: number;
  especificacoes: EspecificacaoPCA[];
  modelos: ModeloComparado[];
}

export interface ResultadoComparado {
  especificacao: string;
  modelo: string;
  dentro_amostra: MetricasEscalaTaxa;
  fora_amostra: MetricasFolds;
  oof: MetricasEscalaTaxa;
  observado_previsto: PontoObservadoPrevisto[];
}

export interface Comparacao {
  amostra: {
    ano: number;
    pop_minima: number;
    n: number;
    n_pop_minima: number;
    n_sem_y: number;
    n_x_incompleto: number;
  };
  particoes: ParticoesCV;
  resultados: ResultadoComparado[];
  ressalvas: string[];
}

// ---------------------------------------------------------------- seleção de variáveis (schema_selecao.py)

export type MetodoSelecao = 'exaustivo' | 'forward' | 'backward' | 'substituicao';
export type CriterioSelecao = 'rmse_cv' | 'aic' | 'bic' | 'r2_ajustado';

export interface PayloadSelecao {
  ano_referencia: number;
  pop_minima: number;
  /** Ausente: as 18 variáveis da PCA (padrão do backend). */
  candidatas?: string[];
  n_variaveis: number;
  vif_maximo: number;
  metodo: MetodoSelecao;
  criterio: CriterioSelecao;
  transformation: Transformacao;
  top: number;
  avaliacao_aninhada: boolean;
}

export interface CombinacaoAvaliada {
  posicao: number;
  variaveis: string[];
  vif: Record<string, number>;
  vif_max: number;
  atende_vif: boolean;
  r_quadrado: number;
  r_quadrado_ajustado: number;
  aic: number;
  bic: number;
  rmse_cv: number;
  rmse_cv_dp: number;
  r_quadrado_cv: number;
}

export interface PassoSelecao {
  acao: 'entra' | 'sai' | 'sai_vif' | 'troca';
  variavel: string | null;
  sai: string | null;
  entra: string | null;
  criterio: number | null;
  vif: number | null;
}

export interface ResultadoSelecao {
  metodo: string;
  criterio: string;
  n_variaveis: number;
  vif_maximo: number;
  transformacao_y: string;
  n_candidatas: number;
  n_avaliadas: number;
  n_rejeitadas_vif: number;
  ranking: CombinacaoAvaliada[];
  caminho: PassoSelecao[];
  aninhada: {
    rmse_media: number;
    rmse_dp: number;
    r_quadrado_media: number;
    r_quadrado_dp: number;
    por_fold: { variaveis: string[]; mse: number; rmse: number; mae: number; r_quadrado: number; corr_quadrado: number }[];
  } | null;
  ols_melhor: ResultadoOLS | null;
  amostra: Comparacao['amostra'];
  ressalvas: string[];
}

// ---------------------------------------------------------------- otimizações do RF (schema_rf.py)

export interface OtimizacaoRF {
  cod_otimizacao: string;
  ano_dados: number;
  especificacao: string;
  pop_minima: number;
  n_amostra: number;
  n_iter: number;
  semente: number;
  melhores_hiperparametros: Record<string, unknown>;
  r2_cv_completo: number;
  rmse_cv_completo: number;
  r2_externo_media: number;
  r2_externo_dp: number;
  rmse_externo_media: number;
  versao_sklearn: string;
  duracao_s: number;
  eh_padrao: boolean;
  criado_em: string;
}

/** `resultado` é um dict no backend; tipado aqui pelo que a CLI grava (otimizacao_rf.py). */
export interface DetalheOtimizacaoRF extends OtimizacaoRF {
  espaco_busca: Record<string, unknown>;
  resultado: {
    cv_completo?: { rmse: number; r_quadrado: number };
    externo?: {
      r_quadrado_media: number;
      r_quadrado_dp: number;
      rmse_media: number;
      rmse_dp: number;
      por_fold: { fold: string; rmse: number; mae: number; r_quadrado: number; hiperparametros: Record<string, unknown> }[];
    };
    ranking?: { posicao: number; rmse_media: number; rmse_dp: number; r_quadrado_media: number; hiperparametros: Record<string, unknown> }[];
  };
}
