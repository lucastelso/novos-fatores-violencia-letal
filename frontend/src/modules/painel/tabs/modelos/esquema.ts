import { paramBooleano, paramEnum, paramInteiro, paramLista, type Parametro } from '../../../../core/hooks/useParametrosUrl';
import { FATORES_PCA } from '../../schemas/comum.schema';

/** Lista de códigos de indicador (validados pelo padrão do backend); vazia = padrão do backend. */
const paramCodigos = (chave: string): Parametro<readonly string[]> => ({
  chave,
  padrao: [],
  ler: textos => {
    const validos = [...new Set(textos.filter(t => /^[a-z0-9_]{1,50}$/.test(t)))];
    return validos.length >= 2 ? validos : undefined;
  },
  escrever: lista => [...lista],
});

// Espelham o backend: temas_pca (especificação tcc) e selecao_service.INDICADORES_DO_DESFECHO
export const VARIAVEIS_PCA_TCC = [
  'pop_total_residente', 'pop_urbana_residente', 'analfabetismo_15_anos', 'ens_fund_25_anos_ou_mais',
  'ens_medio_25_anos_ou_mais', 'coleta_lixo', 'energia_eletrica', 'agua_esgotamento_inadequados',
  'pop_agua_encanada', 'rede_esgoto', 'prop_pobres', 'prop_vulneraveis_pobreza', 'prop_extrem_pobres',
  'theil', 'gini', 'renda_percapita_5_mais_pobre', 'taxa_desocup_18_mais', 'pop_econ_ativa',
] as const;
export const INDICADORES_DO_DESFECHO = new Set([
  'taxa_mvi', 'taxa_homicidios_datasus', 'homicidios_datasus', 'homicidios_feminino', 'homicidios_masculino',
  'homicidios_15_29_anos_datasus', 'homicidios_masculino_15_29_anos',
]);

// Parâmetros da aba Modelos na URL (chaves próprias, sem colidir com as da página e das outras abas)
export const ESQUEMA_MODELOS = {
  modelo: paramEnum('modelo', ['ols', 'multinivel', 'rf', 'cv', 'selecao'], 'ols'),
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
  // Seleção de variáveis
  nVariaveis: paramInteiro('n-variaveis', { min: 1, max: 10, padrao: 5 }),
  vifMaximo: paramEnum('vif-maximo', ['10', '5', '20'], '10'),
  metodo: paramEnum('metodo', ['exaustivo', 'forward', 'backward', 'substituicao'], 'exaustivo'),
  criterio: paramEnum('criterio', ['rmse_cv', 'aic', 'bic', 'r2_ajustado'], 'rmse_cv'),
  transfSelecao: paramEnum('transf-selecao', ['nenhuma', 'boxcox', 'ln', 'log10'], 'nenhuma'),
  aninhada: paramBooleano('aninhada', false),
  candidatas: paramCodigos('candidata'),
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
