import type { AnoDisponivel } from './schemas/meta.schema';

export type AbaPainel = 'visao-geral' | 'descritivas' | 'comparacao' | 'mapa' | 'pca' | 'modelos' | 'anos';
export type SubModelo = 'ols' | 'multinivel' | 'rf' | 'cv' | 'selecao';

/** O que a página passa às abas: o ano e o ajuste da PCA escolhidos (já validados). */
export interface ContextoPainel {
  ano: number;
  /** cod_ajuste do ajuste da PCA; null enquanto `/meta/anos` carrega. */
  ajuste: string | null;
  anoInfo: AnoDisponivel | undefined;
  /** Anos com a taxa de MVI (base das séries). */
  anosComY: number[];
  /** Navega para outra aba (e sub-tela de Modelos). */
  navegar: (aba: AbaPainel, modelo?: SubModelo) => void;
}
