// Textos da ajuda (?) dos testes e das métricas: o que é, a hipótese nula (nos testes) e como ler.
export interface EntradaGlossario {
  titulo: string;
  oQue: string;
  h0?: string;
  comoLer: string;
}

export const GLOSSARIO = {
  jarque_bera: {
    titulo: 'Jarque-Bera',
    oQue: 'Compara a assimetria e a curtose dos resíduos com as de uma distribuição normal.',
    h0: 'Os resíduos são normais.',
    comoLer: 'p < 0,05 rejeita a normalidade. É sensível a caudas pesadas e, com amostras grandes, rejeita desvios pequenos; leia junto com o Q-Q.',
  },
  shapiro_wilk: {
    titulo: 'Shapiro-Wilk',
    oQue: 'Mede quão bem os resíduos ordenados seguem os quantis esperados de uma normal (W entre 0 e 1; 1 é normal perfeita).',
    h0: 'Os resíduos são normais.',
    comoLer: 'p < 0,05 rejeita a normalidade. A normalidade importa para os intervalos e p-valores em amostras pequenas; com n = 282, os coeficientes continuam consistentes mesmo sem ela.',
  },
  shapiro_francia: {
    titulo: 'Shapiro-Francia',
    oQue: 'Variante do Shapiro-Wilk (escores de Blom, aproximação de Royston), a usada no estudo original.',
    h0: 'Os resíduos são normais.',
    comoLer: 'p < 0,05 rejeita a normalidade. W′ perto de 1 indica resíduos próximos da normal; veja o Q-Q para saber onde está o desvio (em geral nas caudas).',
  },
  breusch_pagan: {
    titulo: 'Breusch-Pagan',
    oQue: 'Testa se a variância dos resíduos muda com os regressores (ou com o ŷ), isto é, heterocedasticidade.',
    h0: 'A variância dos resíduos é constante.',
    comoLer: 'p < 0,05 indica heterocedasticidade: os erros-padrão clássicos ficam errados. Os robustos (HC3) corrigem isso; no gráfico de resíduos × ajustados, aparece como um funil.',
  },
  moran: {
    titulo: 'I de Moran',
    oQue: 'Mede se municípios vizinhos (os k mais próximos pelos centroides do IBGE) têm valores parecidos: autocorrelação espacial. Vai de cerca de −1 a 1; perto de zero, sem padrão.',
    h0: 'Não há autocorrelação espacial.',
    comoLer: 'Nos resíduos, I positivo e p < 0,05 indicam dependência espacial que o modelo não capturou: erros-padrão otimistas e possíveis processos regionais omitidos. Nos resíduos de OLS, o teste é analítico (Cliff e Ord); nos demais, por permutação.',
  },
  vif: {
    titulo: 'VIF (fator de inflação da variância)',
    oQue: 'Quanto a variância de um coeficiente aumenta porque o regressor é explicado pelos outros (multicolinearidade). VIF = 1 / (1 − R²) da regressão do regressor nos demais.',
    comoLer: 'Acima de 5 merece atenção; acima de 10, a colinearidade é severa e os coeficientes ficam instáveis. Não afeta a previsão, afeta a leitura de cada coeficiente.',
  },
  icc: {
    titulo: 'ICC (correlação intraclasse)',
    oQue: 'Parcela da variância total (na escala do ajuste) que está entre grupos: τ₀₀ / (τ₀₀ + σ²). No modelo nulo, sem fatores; no final, depois deles.',
    comoLer: 'ICC de 0,35 quer dizer que 35% da variação está entre UFs, e que dois municípios da mesma UF são mais parecidos que dois quaisquer. Com 3 níveis, há também a parcela da região. Com inclinação aleatória, vale onde os fatores são zero.',
  },
  nakagawa: {
    titulo: 'R² de Nakagawa (marginal e condicional)',
    oQue: 'Generalização do R² para modelos mistos. Marginal: variância explicada só pelos efeitos fixos (os fatores). Condicional: pelos fixos e pelos efeitos de grupo juntos. Forma de Johnson (2014), válida com inclinações aleatórias.',
    comoLer: 'A distância entre os dois mostra quanto os grupos (UF, região) explicam além dos fatores. É calculado na escala do ajuste (Box-Cox, se houver), dentro da amostra.',
  },
  pseudo_r2: {
    titulo: 'Pseudo-R² do TCC',
    oQue: 'O "R² ≈ 0,617" do estudo original: o quadrado da correlação entre a taxa observada e a prevista com os efeitos de UF, dentro da amostra, revertida da Box-Cox.',
    comoLer: 'Mede aderência, não previsão: usa os efeitos de UF estimados com os próprios dados. Para comparar modelos, use o R² fora da amostra.',
  },
  r2: {
    titulo: 'R²',
    oQue: 'Proporção da variância de y explicada pelo modelo, dentro da amostra: 1 − SQR/SQT.',
    comoLer: 'Com transformação de y, o R² do ajuste está na escala transformada; o da escala da taxa é o comparável entre modelos. Dentro da amostra, sempre otimista.',
  },
  r2_ajustado: {
    titulo: 'R² ajustado',
    oQue: 'R² penalizado pelo número de regressores.',
    comoLer: 'Só cresce se o regressor novo melhora o ajuste mais do que o acaso explicaria.',
  },
  r2_fora: {
    titulo: 'R² fora da amostra',
    oQue: 'R² das previsões de municípios que o modelo não viu: validação cruzada 5×3 (cada município fica no teste uma vez por repetição), 1 − SQR/SQT de cada fold, com a média do teste no SQT.',
    comoLer: 'É a medida honesta de capacidade de previsão e a que compara modelos. Pode ser negativo: o modelo prevê pior que a média do próprio fold (comum com transformações revertidas e municípios extremos, como São Paulo, ou quando só os efeitos fixos de um multinível são usados).',
  },
  r2_fora_fixos: {
    titulo: 'R² fora da amostra, só os fatores',
    oQue: 'O mesmo R² fora da amostra, mas prevendo só com os efeitos fixos do multinível (sem o efeito da UF).',
    comoLer: 'Valores perto de zero ou negativos dizem que, sem a UF, os cinco fatores não preveem melhor que a média. No REML, os efeitos fixos são estimados descontando o efeito dos grupos, e não para prever sem eles; com Box-Cox, a reversão amplifica os erros. Por isso fica abaixo do R² da regressão linear simples.',
  },
  rmse: {
    titulo: 'RMSE e MAE',
    oQue: 'Erro quadrático médio (raiz) e erro absoluto médio das previsões, em mortes por 100 mil habitantes.',
    comoLer: 'Mesma unidade da taxa. O RMSE pesa mais os erros grandes; o MAE é o erro típico.',
  },
  aic_bic: {
    titulo: 'AIC e BIC',
    oQue: 'Critérios de informação: −2 × log-verossimilhança mais uma penalidade pelo número de parâmetros (maior no BIC).',
    comoLer: 'Menor é melhor, só entre modelos com o mesmo y e a mesma amostra. No multinível, só existem com ML (sob REML, não comparam efeitos fixos diferentes).',
  },
  ame: {
    titulo: 'AME (efeito marginal médio)',
    oQue: 'Quanto a taxa (por 100 mil) varia, em média, quando o fator aumenta uma unidade, calculado na escala da taxa a partir do modelo transformado. IC pelo método delta.',
    comoLer: 'É o número interpretável na escala original. Associação, não efeito causal; e o fator é um escore da PCA, não uma variável observada.',
  },
  replicacao_tcc: {
    titulo: 'Replicação do TCC (Tabela 10)',
    oQue: 'A inversa da transformação aplicada a cada coeficiente separadamente, como no estudo original.',
    comoLer: 'Serve só para conferir o PDF. No intercepto, é a taxa prevista com os fatores em zero; nas inclinações, não é efeito na escala da taxa (a reversão não é linear): use o AME.',
  },
  blup: {
    titulo: 'BLUP (efeito do grupo)',
    oQue: 'A estimativa do desvio de cada grupo (UF ou região) em relação à média, já "encolhida" para zero conforme o tamanho do grupo.',
    comoLer: 'UFs com poucos municípios ficam perto de zero (pouca informação). O intervalo vem da variância condicional; intervalos que cruzam o zero não distinguem a UF da média.',
  },
  lambda_boxcox: {
    titulo: 'Box-Cox (λ)',
    oQue: 'Transformação de potência de y + 1 que aproxima os resíduos da normal; λ é estimado por máxima verossimilhança.',
    comoLer: 'λ = 1 é sem transformação; λ = 0, o log. As previsões são revertidas para a escala da taxa (mediana condicional).',
  },
  pearson: {
    titulo: 'r de Pearson e ρ de Spearman',
    oQue: 'Pearson mede associação linear; Spearman, associação monotônica (pelos postos, robusta a extremos).',
    comoLer: 'De −1 a 1. Correlação entre territórios não é causa e não vale para indivíduos; em agregados (UF, região), costuma ser mais forte que entre municípios.',
  },
  variancia_explicada: {
    titulo: 'Variância explicada',
    oQue: 'Parcela da variância das variáveis de um tema resumida pelo primeiro componente principal.',
    comoLer: 'Perto de 100%: as variáveis do tema andam juntas (ex.: população total e urbana). Perto de 50% com duas variáveis: elas quase não se correlacionam, e o fator mistura coisas diferentes.',
  },
  permutacao: {
    titulo: 'Importância por permutação',
    oQue: 'Quanto o R² fora da amostra cai quando os valores de um fator são embaralhados.',
    comoLer: 'Mede dependência do modelo no fator, sem direção (não diz se aumenta ou diminui a taxa) e sem causalidade. Fatores correlacionados dividem a importância.',
  },
  pdp: {
    titulo: 'Dependência parcial (PDP)',
    oQue: 'A previsão média do random forest quando só um fator varia e os outros ficam como estão.',
    comoLer: 'Mostra a forma da associação (se sobe, desce, satura). Com fatores correlacionados, mistura combinações improváveis de valores.',
  },
  validacao_temporal: {
    titulo: '"Validação temporal"',
    oQue: 'O modelo de 2010 avaliado contra a taxa de outros anos, com os mesmos municípios e os fatores de 2010.',
    comoLer: 'Mede a persistência da taxa de cada município, não previsão: anos anteriores a 2010 têm R² parecido com os posteriores.',
  },
  avaliacao_aninhada: {
    titulo: 'Avaliação aninhada',
    oQue: 'Refaz a seleção de variáveis inteira no treino de cada fold externo e mede no teste.',
    comoLer: 'Estima o desempenho do procedimento, sem o otimismo de escolher a melhor combinação olhando o mesmo critério. A diferença para o critério é o viés da seleção.',
  },
  oof: {
    titulo: 'Previsões fora da amostra empilhadas',
    oQue: 'Cada município previsto pelo modelo do fold em que estava no teste; as métricas usam as 282 previsões juntas.',
    comoLer: 'Complementa a média dos folds; as duas costumam ser próximas.',
  },
  quantis: {
    titulo: 'Classes por quantis',
    oQue: 'Cada cor reúne um número parecido de municípios.',
    comoLer: 'Destaca a ordem, não a distância entre os valores. A cor marca a área do município, não a população.',
  },
} satisfies Record<string, EntradaGlossario>;

export type ChaveAjuda = keyof typeof GLOSSARIO;
