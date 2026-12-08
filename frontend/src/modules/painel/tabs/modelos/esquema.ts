import { paramBooleano, paramEnum, paramInteiro, paramLista } from '../../../../core/hooks/useParametrosUrl';
import { FATORES_PCA } from '../../schemas/comum.schema';

// Parâmetros da aba Modelos na URL (chaves próprias, sem colidir com as da página e das outras abas)
export const ESQUEMA_MODELOS = {
  modelo: paramEnum('modelo', ['ols', 'multinivel', 'rf', 'cv'], 'ols'),
  // OLS
  transf: paramEnum('transf', ['boxcox', 'ln', 'log10', 'nenhuma'], 'boxcox'),
  cov: paramEnum('cov', ['HC3', 'HC2', 'HC1', 'HC0', 'nonrobust'], 'HC3'),
  testeNorm: paramEnum('teste-norm', ['shapiro-francia', 'shapiro-wilk'], 'shapiro-francia'),
  fatores: paramLista('fatores', FATORES_PCA, FATORES_PCA),
  k: paramInteiro('k', { min: 2, max: 20, padrao: 5 }),
  // Multinível
  inclinacao: paramEnum('inclinacao', ['fator_emprego', 'nenhuma', ...FATORES_PCA.filter(f => f !== 'fator_emprego')], 'fator_emprego'),
  grupo: paramEnum('grupo', ['uf', 'regiao'], 'uf'),
  reml: paramBooleano('reml', true),
  previsto: paramEnum('previsto', ['condicional', 'marginal', 'fora'], 'condicional'),
  // Random forest
  hiper: paramEnum('hiper', ['tcc', 'otimizado'], 'tcc'),
  vistaRf: paramEnum('vista-rf', ['fora', 'particao'], 'fora'),
  pdp: paramEnum('pdp', FATORES_PCA, 'fator_emprego'),
  // Comparação
  especificacoes: paramLista('especificacoes', ['tcc', 'taxa_pea'], ['tcc']),
};

export const OPCOES_TRANSFORMACAO = [
  { valor: 'boxcox', rotulo: 'Box-Cox (TCC)' },
  { valor: 'ln', rotulo: 'ln(y + 1)' },
  { valor: 'log10', rotulo: 'log10(y + 1)' },
  { valor: 'nenhuma', rotulo: 'Nenhuma' },
] as const;

export const ROTULO_ESCALA = (transformacao: string) =>
  transformacao === 'nenhuma'
    ? 'ŷ na escala da taxa (por 100 mil habitantes).'
    : 'ŷ revertido da transformação para a escala da taxa (estima a mediana condicional).';
