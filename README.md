# [Novos] Fatores Socioeconômicos da Violência Letal Urbana

**Uma abordagem multinível e de aprendizado de máquina em municípios brasileiros: replicação do estudo de 2010 e extensão para o Censo de 2022**

Este repositório reconstrói, como sistema aberto e reprodutível, o trabalho de conclusão de curso da especialização em Data Science & Analytics (USP/ESALQ, 2025), *Fatores socioeconômicos da Violência Letal Urbana: uma análise multinível e de aprendizado de máquina em municípios brasileiros*. O estudo original analisou 282 municípios com pelo menos 100 mil habitantes em 2010, condensou 18 indicadores socioeconômicos em cinco fatores temáticos por Análise de Componentes Principais (PCA) e comparou cinco modelos para a taxa de Mortes Violentas Intencionais (MVI) por 100 mil habitantes. O objetivo deste projeto é duplo: (i) disponibilizar publicamente todas as descritivas, modelos e testes de validação de 2010 num painel interativo; e (ii) permitir que a mesma pesquisa seja refeita com os dados do Censo de 2022, sem reescrever o código.

<table>
  <tr>
    <th>Modo claro</th>
    <th>Modo escuro</th>
  </tr>
  <tr>
    <td><img src="docs/imagens/painel/multinivel_claro.webp" alt="Modelo multinível no painel, em modo claro: indicadores de ajuste, observado × previsto com cores por região e componentes de variância"></td>
    <td><img src="docs/imagens/painel/multinivel_escuro.webp" alt="Modelo multinível no painel, em modo escuro: indicadores de ajuste, observado × previsto com cores por região e componentes de variância"></td>
  </tr>
</table>

*Modelo multinível (RLMM-BC) de 2010 no painel: ICC, R² de Nakagawa, desempenho dentro e fora da amostra, observado × previsto com os municípios coloridos por região e componentes de variância. Mais telas na seção [1.4](#14-o-painel).*

---

## 1. O que este projeto faz melhor do que o original

O TCC respondeu à sua pergunta de pesquisa, mas foi construído como uma sequência de notebooks e arquivos intermediários. Isso tem custos conhecidos: resultados difíceis de auditar, números publicados que não podem ser reproduzidos a partir do código sem conhecer etapas implícitas, e nenhuma forma de repetir a análise com dados novos sem retrabalho manual. As melhorias abaixo atacam esses três problemas. A coluna *Situação* distingue o que já está implementado e verificado do que está planejado (o plano detalhado fica em [`docs/diagnostico_e_roadmap.md`](docs/diagnostico_e_roadmap.md)).

### 1.1 Rigor metodológico e transparência

| Melhoria | Original (2025) | Este projeto | Situação |
|---|---|---|---|
| **Reprodução verificável dos números** | Os coeficientes publicados não podiam ser obtidos a partir do código sem conhecer etapas não documentadas | Testes automatizados reproduzem a PCA de 2010 (escores com erro < 2×10⁻⁴; Tabelas 4 a 7 do estudo), o OLS (coeficientes com erro < 10⁻⁴, R² = 0,2118), o λ da Box-Cox (0,2138) e o teste de Shapiro-Francia do pacote de referência | Feito |
| **Correção da Tabela 10** | Os coeficientes "normalizados" do RLM-BC e do RLMM-BC eram a inversa da Box-Cox aplicada a cada coeficiente, o que não corresponde ao efeito na escala da taxa | Verificado e documentado; o OLS e o multinível devolvem o β na escala transformada com IC 95%, o efeito marginal médio (AME) na escala da taxa, com erro-padrão pelo método delta, e uma coluna de replicação com os números originais (Tabela 10 reproduzida) | Feito |
| **Multicolinearidade medida da forma usual** | O VIF das variáveis brutas (Tabela 4) foi calculado sem intercepto, o que infla as variáveis de média alta (energia elétrica: 4.283,77) | O VIF usual, com intercepto, ao lado do VIF da replicação. A PCA continua justificada (12 das 18 variáveis acima de 10), mas as variáveis de infraestrutura não tinham colinearidade severa (energia elétrica: 5,1) | Feito |
| **Fator Emprego sem o tamanho do município** | A PEA entrava como contagem, praticamente não correlacionada com a taxa de desocupação (r = −0,004); o fator Emprego carregava o tamanho do município (r = 0,695 com o fator População) | Variante da PCA com a taxa de atividade (PEA / população × 100) no lugar da PEA absoluta: variância explicada de 50,2% para 84,4% e correlação com População de 0,695 para 0,038. A especificação do TCC continua gravada e é a padrão | Feito (escolha da padrão em aberto) |
| **Variável dependente sem ambiguidade** | Duas variáveis diferentes com o mesmo nome `TAXA_VIOLENCIA`: homicídios do DATASUS por habitante na base completa e a taxa de MVI do IPEA na base de modelagem (diferentes em 281 dos 282 municípios) | Códigos distintos no catálogo (`taxa_mvi`, a variável dependente, e `taxa_homicidios_datasus`), cada um com definição e fonte | Feito |
| **Métricas comparáveis entre modelos** | O R² ≈ 0,617 (multinível) e o R² ≈ 0,683 (*random forest*) vinham de métricas, alvos e partições diferentes | Todos os modelos avaliados nas mesmas partições de validação cruzada repetida (5×3) e com as mesmas métricas, na escala da taxa. Fora da amostra, o R² do RLM cai de 0,212 para 0,110 e o do *random forest* do TCC, de 0,734 para 0,221; o do multinível, com o efeito da UF e a PCA reajustada em cada partição, fica em 0,339 (0,442 só com o intercepto aleatório) | Feito |
| **Validação sem vazamento de informação** | PCA, padronização, λ da Box-Cox e hiperparâmetros ajustados na amostra inteira antes de qualquer partição | Padronização, PCA temática, λ da Box-Cox e modelo ajustados apenas no treino de cada partição; a amostra completa continua sendo usada para a inferência sobre os coeficientes de 2010, como na replicação | Feito |
| **Pressupostos verificados de forma sistemática** | Normalidade, heterocedasticidade e VIF | Acrescenta intervalos de confiança, autocorrelação espacial dos resíduos (I de Moran, com vizinhança pelos centroides do IBGE), dependência parcial (PDP) para o *random forest*, o ICC dos modelos nulo e final, o R² de Nakagawa válido para inclinações aleatórias e a normalidade dos efeitos de UF | Feito |
| **Ressalvas explícitas** | Interpretações causais implícitas ("a educação exerce efeito redutor") | Toda resposta de modelo acompanha as ressalvas de associação × causalidade, de falácia ecológica e de desempenho dentro × fora da amostra | Feito |

### 1.2 Reprodutibilidade e extensão para 2022

| Melhoria | Original (2025) | Este projeto | Situação |
|---|---|---|---|
| **Banco de dados de verdade** | Coleção de arquivos `.parquet` intermediários (brutos, filtrados, fatores) | PostgreSQL 17 com schema versionado por migrações (Alembic) e dump versionado, para que qualquer máquina suba o mesmo banco | Feito |
| **Reconstrução do zero** | O pipeline partia de arquivos intermediários gerados em notebooks (base filtrada, `fatores_pca.parquet`), sem um caminho único dos dados brutos ao resultado | Um comando (`backend/scripts/reproduzir_2010.sh`) reconstrói o banco a partir dos arquivos versionados; o resultado tem schema e conteúdo idênticos aos do banco de desenvolvimento (verificado por hash) | Feito |
| **Dados longitudinais** | Uma tabela larga com o ano fixo no nome das colunas | Tabela fato em formato longo (município × indicador × ano), carregada por fontes declarativas: o Censo de 2022 entra como uma fonte nova, sem mudar o schema nem a carga. A série de MVI de 2008 a 2022 já está no banco | Feito |
| **PCA auditável e versionada** | Escores salvos sem cargas, médias ou desvios | Cada ajuste da PCA guarda cargas, variância explicada e parâmetros da padronização, o que permite projetar 2022 nas cargas de 2010 (a projeção dos próprios dados de 2010 reproduz o ajuste com erro < 10⁻¹⁰) ou reajustar a PCA; um comando gera cada ajuste | Feito |
| **Orientação dos fatores estável** | Sinais de Infraestrutura e Emprego invertidos à mão sobre o resultado do scikit-learn, cuja regra de sinal mudou entre versões (na 1.9, o fator Emprego sai invertido em relação ao TCC) | O sinal de cada fator é fixado por uma variável âncora com peso positivo (por exemplo, água encanada em Infraestrutura), em qualquer versão | Feito |
| **Ambiente fixado** | `requirements.txt` com faixas de versão (`>=`, `<`), sem lock | `uv.lock` com todas as versões, imagem Docker com versões fixas (inclusive o Julia, com sha256, e os pacotes Julia num `Manifest.toml` versionado) e sementes aleatórias fixas | Feito |

### 1.3 Engenharia do sistema

| Melhoria | Original (2025) | Este projeto | Situação |
|---|---|---|---|
| **Manipulação de dados** | pandas | Polars (motor em Rust, multithread, tipagem estrita); o pandas só existe como dependência transitiva do statsmodels | Feito |
| **Modelos lineares** | `statsmodels.formula` sobre DataFrames do pandas | API matricial do statsmodels sobre arrays NumPy | Feito |
| **Modelo multinível** | `MixedLM` do statsmodels, que não convergiu com inclinações aleatórias para todos os fatores | MixedModels.jl (Julia), num processo dedicado, com pacotes pré-compilados na imagem; o MixedLM do statsmodels fica como referência nos testes. Reproduz o notebook do estudo em todos os parâmetros e diagnósticos | Feito |
| **Concorrência** | Execução sequencial em notebook | E/S assíncrona (FastAPI, SQLAlchemy async, psycopg 3); modelos num *pool* de processos que se recupera da queda de um worker; fila limitada com resposta 429; cache das respostas | Feito |
| **Apresentação** | Gráficos estáticos (matplotlib/seaborn) | Painel web público (React + TypeScript + ECharts), em temas claro e escuro, com o gráfico observado × previsto e todos os testes de validação ao lado de cada modelo, explicação (?) de cada teste e métrica, cores por região nos gráficos de pontos, cada gráfico também em tabela e ampliável, e um mapa municipal (indicadores, com a cor segundo o sentido do indicador, e resíduos dos modelos) | Feito (falta o 2010 × 2022) |
| **Segurança** | Não se aplicava | API somente leitura e sem login; ETL só por linha de comando; Nginx com TLS, cabeçalhos de segurança e limite de requisições; contêineres sem root | Parcial (endurecimento final na Etapa 7) |
| **Testes** | Nenhum | 245 testes automatizados, sem banco, incluindo os valores de referência do estudo | Feito |

### 1.4 O painel

O painel público reúne as descritivas, a PCA, os modelos com todos os testes de validação e o mapa municipal. Cada gráfico pode ser lido como tabela e ampliado; cada teste e métrica tem uma explicação (?) do que verifica, da hipótese nula e de como ler; e os gráficos de pontos podem ser coloridos por região. Há tema claro e escuro: as imagens abaixo seguem o tema em que esta página é exibida.

<table>
<tr>
<td width="50%">

**Visão geral.** Os achados principais, com os números de 2010 e o acesso às demais telas.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/visao_geral_escuro.webp">
  <img src="docs/imagens/painel/visao_geral_claro.webp" alt="Visão geral no painel">
</picture>

</td>
<td width="50%">

**Descritivas.** Distribuição de cada indicador por UF ou região, distribuição na amostra e série 2008–2022 da taxa de MVI.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/descritivas_escuro.webp">
  <img src="docs/imagens/painel/descritivas_claro.webp" alt="Descritivas no painel">
</picture>

</td>
</tr>
<tr>
<td width="50%">

**PCA temática.** Variância explicada por tema, cargas fatoriais, VIF antes da PCA e correlação entre os fatores.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/pca_escuro.webp">
  <img src="docs/imagens/painel/pca_claro.webp" alt="PCA temática no painel">
</picture>

</td>
<td width="50%">

**Regressão linear.** Observado × previsto, pressupostos com a explicação de cada teste (?), VIF e coeficientes com o efeito marginal médio.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/ols_escuro.webp">
  <img src="docs/imagens/painel/ols_claro.webp" alt="Regressão linear no painel">
</picture>

</td>
</tr>
<tr>
<td width="50%">

**Random forest.** Desempenho fora da amostra, importância por permutação, dependência parcial e a “validação temporal” do estudo.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/random_forest_escuro.webp">
  <img src="docs/imagens/painel/random_forest_claro.webp" alt="Random forest no painel">
</picture>

</td>
<td width="50%">

**Comparação de modelos.** Todos os modelos, inclusive o multinível, nas mesmas partições da validação cruzada, com a PCA reajustada em cada uma.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/comparacao_modelos_escuro.webp">
  <img src="docs/imagens/painel/comparacao_modelos_claro.webp" alt="Comparação de modelos no painel">
</picture>

</td>
</tr>
<tr>
<td width="50%">

**Mapa.** Indicadores por município, com a cor pelo sentido do indicador (vermelho: valor alto desfavorável; azul: favorável), e resíduos dos modelos.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/mapa_escuro.webp">
  <img src="docs/imagens/painel/mapa_claro.webp" alt="Mapa no painel">
</picture>

</td>
<td width="50%">

**Multinível.** Dois ou três níveis (UF e região) e qualquer combinação de inclinações aleatórias.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/imagens/painel/multinivel_escuro.webp">
  <img src="docs/imagens/painel/multinivel_claro.webp" alt="Multinível no painel">
</picture>

</td>
</tr>
</table>

---

## 2. Metodologia

### 2.1 Desenho e amostra

Trata-se de um estudo observacional transversal (Kellstedt e Whitten, 2018), com o município como unidade de análise. A base de 2010 contém 5.565 municípios. Como as taxas de violência são padronizadas por 100 mil habitantes e municípios pequenos produzem taxas instáveis, a amostra se restringe aos municípios com pelo menos 100 mil habitantes: 283 em 2010, dos quais um (Moji das Cruzes/SP) não tem taxa de violência na fonte, o que resulta em **n = 282**. As conclusões valem apenas para municípios com essas características.

### 2.2 Variável dependente

Taxa de Mortes Violentas Intencionais por 100 mil habitantes (MVI, soma de Crimes Violentos Letais Intencionais e Mortes por Intervenção de Agente do Estado), calculada pelo IPEA com base no DATASUS. A série disponível vai de 2008 a 2022, o que permite tanto a validação temporal dos modelos de 2010 quanto a análise de 2022. Em 2010: média de 31,60, desvio-padrão de 22,59, mediana de 25,30 e máximo de 113,67, uma distribuição com forte assimetria positiva.

### 2.3 Variáveis explicativas e PCA temática

Dezoito indicadores (IBGE, Atlas do Desenvolvimento Humano e IPEA) apresentavam multicolinearidade grave. Seguindo Ribeiro e Cano (2016), aplicou-se uma PCA por tema, com padronização prévia, extraindo o primeiro componente de cada um:

| Fator | Indicadores | Variância explicada |
|---|---|---|
| População | população total e urbana | 99,99% |
| Educação | analfabetismo (15+), ensino fundamental e médio completos (25+) | 84,10% |
| Infraestrutura | energia elétrica, coleta de lixo, água encanada, rede de esgoto, água e esgotamento inadequados | 66,86% |
| Pobreza e desigualdade | Gini, Theil, proporção de pobres, extremamente pobres e vulneráveis, renda do quinto mais pobre | 68,73% |
| Emprego | população economicamente ativa, taxa de desocupação (18+) | 50,21% |

O sinal de um componente principal é arbitrário (v e −v explicam a mesma variância). No estudo original, os sinais de Infraestrutura e Emprego foram invertidos para que valores altos indicassem melhor condição; aqui, a mesma orientação é fixada por uma variável âncora em cada tema, que deve ter peso positivo (população total, ensino fundamental completo, água encanada, proporção de pobres e PEA). A inversão manual dependia da regra de sinal do scikit-learn, que mudou entre versões. Como cada fator é extraído dentro do seu tema, a ortogonalidade é apenas parcial: os fatores continuam correlacionados entre si (maior |r| = 0,784), mas todos com VIF abaixo de 5. Dois limites de construto merecem registro: o fator População mede tamanho, e não densidade; e o fator Emprego combina, com pesos iguais, uma contagem (a PEA) e uma taxa praticamente não correlacionada com ela (r = −0,004). Por isso o Emprego carrega tamanho populacional (r = 0,695 com o fator População).

**Variante do fator Emprego.** Para separar mercado de trabalho e tamanho, a especificação `taxa_pea` substitui a PEA absoluta pela taxa de atividade (PEA / população total × 100), mantendo os outros quatro temas. Nos 282 municípios, a taxa de atividade correlaciona-se com a desocupação (r = −0,689), e o fator passa a explicar 84,4% da variância do tema (50,2% na especificação original); a correlação com o fator População cai de 0,695 para 0,038. A colinearidade, porém, desloca-se: o novo Emprego correlaciona-se com Pobreza e Desigualdade (r = −0,762, contra −0,405), cujo VIF sobe de 4,58 para 5,07, enquanto o VIF de População cai de 3,01 para 1,16. O denominador é a população total, e não a população em idade ativa, que não está na base. A especificação original continua gravada (`pca_2010`, `legado_2010`) e segue como padrão; a comparação preditiva entre as duas, nas mesmas partições, é parte da validação comum.

**Sobre o VIF.** A Tabela 4 do estudo original (VIF entre 8,15 e 8.324,28) foi calculada sem intercepto. Nessa forma o R² auxiliar não é centrado, e o VIF cresce com a razão entre a média e o desvio da variável, não só com a colinearidade. Com o VIF usual, com intercepto, 12 das 18 variáveis continuam acima de 10 (as duas de população, perto de 7.000 e 5.400; PEA, 698; proporções de pobreza, de 64 a 269; Theil, Gini e escolaridade, de 42 a 57), o que mantém a justificativa da PCA. As variáveis de infraestrutura, porém, ficam entre 2,3 e 6,8 (energia elétrica: 5,1, contra 4.283,77 na Tabela 4). O painel mostra as duas versões; o VIF dos fatores (Tabela 7, todos abaixo de 5) é o mesmo nas duas, porque os escores têm média zero.

### 2.4 Modelos

1. **RLM**: regressão linear múltipla por mínimos quadrados ordinários.
2. **Log-RLM**: RLM com ln(y + 1).
3. **RLM-BC**: RLM com a transformação de Box-Cox de y + 1 (λ = 0,2138 em 2010).
4. **RLMM-BC**: modelo multinível com Box-Cox, municípios no nível 1 e UFs no nível 2, intercepto e inclinação do fator Emprego aleatórios, estimado por máxima verossimilhança restrita (REML).
5. **RFR**: *random forest regressor*.

Os pressupostos dos modelos paramétricos são verificados por Shapiro-Wilk e Shapiro-Francia (normalidade dos resíduos), Breusch-Pagan (heterocedasticidade) e VIF (multicolinearidade). No modelo multinível, acrescentam-se o ICC e os R² marginal e condicional de Nakagawa e Schielzeth. Por se tratar de unidades territoriais, a autocorrelação espacial dos resíduos (I de Moran) também é testada (seção 2.8).

### 2.5 Sobre os números de destaque do estudo original

A reprodução do código legado mostrou que os dois números de destaque do TCC não são comparáveis entre si:

- o **R² ≈ 0,617** do RLMM-BC é o quadrado da correlação entre a taxa observada e a prevista, com previsões condicionais (que incluem os efeitos aleatórios estimados de cada UF) revertidas da Box-Cox e calculadas dentro da amostra. Os R² de Nakagawa do mesmo modelo, na forma de Johnson (2014) para inclinações aleatórias, são 0,215 (marginal) e 0,513 (condicional);
- o **R² ≈ 0,683** do RFR é o desempenho do modelo contra a taxa de **2011**, com 94% dos municípios presentes no treino. O R² nos 6% de teste foi de 0,430.

Na Tabela 9, o MSE e o RMSE de Log-RLM e RLM-BC estão na escala da taxa (previsões revertidas), mas o R² está na escala transformada. Na escala da taxa, o R² dentro da amostra é 0,149 (Log-RLM) e 0,176 (RLM-BC), abaixo do RLM (0,212): as transformações não melhoraram o ajuste na escala que interessa, o que é coerente com o MSE maior.

Além disso, os coeficientes "normalizados" da Tabela 10 do TCC são `inv_boxcox(β, λ) − 1` aplicados a cada coeficiente separadamente. Para o intercepto, isso equivale à taxa prevista com todos os fatores em zero; para as inclinações, não equivale ao efeito na escala da taxa, porque a inversa da Box-Cox não é linear. Os detalhes e as verificações estão em [`docs/ESTADO_ATUAL.md`](docs/ESTADO_ATUAL.md) (§4.6).

### 2.6 Desempenho fora da amostra e casos influentes

A comparação honesta usa as mesmas 15 partições (validação cruzada 5×3, semente 42) para todos os modelos, com a PCA, a padronização e o λ da Box-Cox ajustados só no treino de cada partição. Nos 282 municípios de 2010:

| Modelo | R² dentro da amostra | R² fora da amostra (média ± dp dos folds) | RMSE fora da amostra |
|---|---|---|---|
| RLM | 0,212 | 0,110 ± 0,122 | 20,9 |
| Log-RLM | 0,149 | −0,906 ± 2,641 | 26,7 |
| RLM-BC | 0,176 | −0,121 ± 0,597 | 22,8 |
| *Random forest* (hiperparâmetros do TCC) | 0,734 | 0,221 ± 0,070 | 19,6 |
| RLMM-BC (com o efeito estimado da UF)¹ | 0,593 | 0,394 ± 0,152 | 17,2 |
| RLMM-BC, só os efeitos fixos¹ | 0,066 | −0,051 ± 0,257 | 22,5 |

¹ Mesmas partições, com o λ e o modelo ajustados no treino, sobre os escores da PCA da amostra inteira (a rota do multinível). O município cuja UF não aparece no treino recebe só os efeitos fixos. Na comparação comum, com a PCA também reajustada no treino de cada partição, o RLMM-BC fica em 0,339 ± 0,256 e a versão só com intercepto aleatório, em 0,442 ± 0,055 (no *random forest*, a diferença entre as duas formas foi nula).

**Por que o R² fora da amostra pode ser negativo.** O R² de cada partição é 1 − SQR/SQT, com a média do próprio teste no SQT: um valor negativo diz que as previsões erram mais que a constante "média do teste", que o modelo não conhece. Não é um erro de cálculo nem um R² de outro tipo; acontece quando a previsão tem viés ou variância maior que a do desfecho. No multinível só com os efeitos fixos, isso é esperado por três razões: (i) sob REML, os efeitos fixos são estimados descontando a variação entre UFs, e não para prever sem ela; (ii) a reversão da Box-Cox amplifica os erros nas previsões altas; e (iii) os cinco fatores sozinhos explicam pouco da variação entre municípios (R² de Nakagawa marginal de 0,215, na escala transformada).

Os R² negativos dos modelos transformados vêm de um único município: São Paulo, cujo fator População fica perto de 27 desvios-padrão da média do treino. Quando São Paulo cai no teste, a reversão exponencial prevê de 257 a 448 mortes por 100 mil habitantes, contra 14,8 observadas. Dentro da amostra, São Paulo também domina a estimação: a distância de Cook é 1,09 (limiar usual de 4/n = 0,014), e sem ele o coeficiente de População na RLM passa de 6,04 para 8,38. O fator População mede tamanho e tem cauda muito longa; tratá-lo (por exemplo, com o logaritmo da população antes da PCA) é uma decisão de método ainda em aberto. Os hiperparâmetros do *random forest* do TCC foram escolhidos com a amostra inteira, o que favorece o modelo. A otimização com validação cruzada aninhada (200 configurações; a PCA reajustada no treino de cada partição externa) estima o desempenho do procedimento inteiro em R² = 0,217 ± 0,045: o mesmo do modelo do TCC fora da amostra. As melhores configurações diferem pouco entre si (RMSE de 19,41 a 19,44), e cada partição externa escolheu uma diferente: com esses cinco fatores, o teto do *random forest* fica em torno de 0,22, e o 0,683 do estudo original nunca dependeu dos hiperparâmetros.

O modelo multinível inverte a ordem relatada no estudo, mas por uma razão que pede cautela na leitura. Com o efeito estimado da UF de cada município, ele prevê melhor que o *random forest* fora da amostra (0,394 contra 0,221), e melhor ainda sem a inclinação aleatória do fator Emprego (0,465 ± 0,058), termo cuja variância (0,040, estimada com 27 UFs, cinco delas com um ou dois municípios) é mal identificada e que o próprio estudo reconheceu não ter evidência de variar entre os estados. Só com os efeitos fixos, isto é, só com os cinco fatores, o mesmo modelo prevê pior que a média (−0,051). O ganho vem da filiação à UF, que o *random forest* não recebe, e não dos fatores socioeconômicos: dentro da amostra, o R² de Nakagawa marginal é 0,215, e o ICC do modelo nulo indica que 35% da variância (na escala Box-Cox) está entre UFs (36% depois dos fatores). A UF resume processos regionais não medidos, e o modelo não diz quais; a leitura permanece associativa.

Duas extensões do multinível ficam disponíveis no painel, ambas sem ganho preditivo em 2010. Com três níveis (municípios em UFs, UFs em regiões), a região concentra 6,7% da variância do modelo nulo e 4,4% da do modelo final, e o R² fora da amostra fica em 0,381 ± 0,187, contra 0,394 com dois níveis: a variação regional já está quase toda nas UFs. Com mais de uma inclinação aleatória (Emprego e Educação), o ajuste fica singular (matriz de covariância dos efeitos no limite do espaço de parâmetros, com correlação estimada de −0,981 entre as duas inclinações) e o R² fora da amostra cai para −0,015 ± 1,165: com 27 UFs, cinco delas com um ou dois municípios, a estrutura aleatória não é identificável e o modelo sobreajusta.

A "validação temporal" do TCC (o modelo de 2010 contra as taxas de 2011 a 2022) mede sobretudo a persistência da taxa de cada município: o mesmo modelo "prevê" 2008 (R² = 0,640) e 2009 (0,636), anos anteriores aos dados, tão bem quanto 2011 (0,683). Como os municípios e o X são os mesmos, não é previsão fora da amostra.

### 2.7 Seleção de variáveis com restrição de multicolinearidade

Como alternativa à PCA, o painel procura, entre os indicadores do ano (exceto o próprio desfecho), o subconjunto de k variáveis brutas cujo VIF fica abaixo de um limite escolhido (padrão: 10) e que tem o melhor desempenho: por busca exaustiva, por *forward*, por *backward* (primeiro descarta a variável de maior VIF até todas ficarem abaixo do limite, depois a que menos piora o critério) ou por substituição (stepwise bidirecional de tamanho fixo). O critério padrão é o RMSE fora da amostra, nas mesmas partições da comparação de modelos; AIC, BIC e R² ajustado também estão disponíveis.

Nas 18 variáveis da PCA de 2010, com k = 5 e VIF ≤ 10, a busca exaustiva avalia 8.568 combinações (3.848 são rejeitadas pelo VIF), e a melhor (água encanada, rede de esgoto, vulneráveis à pobreza, extremamente pobres e desocupação) tem R² fora da amostra de 0,270; os métodos gulosos chegam a outra combinação, com 0,257. Esse número, porém, é otimista, porque é o critério com que a combinação foi escolhida entre milhares. Refazendo a seleção inteira no treino de cada partição externa (avaliação aninhada), o *forward* estima 0,187 ± 0,178, e as variáveis escolhidas mudam de uma partição para outra (rede de esgoto, desocupação e renda do quinto mais pobre aparecem em todas). Os p-valores e intervalos do modelo escolhido também ficam otimistas (inferência pós-seleção), e a resposta da API traz essa ressalva. A comparação com a RLM sobre os cinco fatores (0,110 fora da amostra) opõe um procedimento supervisionado a uma redução que não olha y.

### 2.8 Dependência espacial dos resíduos

O estudo original não testou a dependência espacial. Aqui, a vizinhança entre os municípios da amostra é definida pelos k vizinhos mais próximos (k = 5 por padrão), segundo a distância de grande círculo entre os centroides oficiais do IBGE, com pesos padronizados na linha. A escolha de vizinhos mais próximos, e não de contiguidade, decorre de a amostra reunir apenas municípios com 100 mil habitantes ou mais, que raramente fazem fronteira entre si. Nos resíduos dos modelos de mínimos quadrados, o I de Moran é avaliado pelos momentos exatos de Cliff e Ord (1981), que consideram que os resíduos são uma projeção dos erros; na taxa observada e nos resíduos fora da amostra do *random forest*, por permutação (999 réplicas, semente fixa).

Em 2010, a taxa de MVI é fortemente aglomerada no espaço (I = 0,569), e os cinco fatores pouco reduzem essa estrutura: o I dos resíduos do RLM-BC é 0,460 (z = 14,1; p < 10⁻⁴⁰), resultado estável para k entre 4 e 8 (de 0,49 a 0,38). Os resíduos fora da amostra do *random forest* repetem o padrão (I = 0,385). O pressuposto de independência dos erros, portanto, não se sustenta, e os erros-padrão e p-valores do RLM-BC são otimistas mesmo com a correção HC3, que trata a heterocedasticidade, mas não a dependência. No modelo multinível do estudo, o intercepto aleatório de UF reduz o I dos resíduos condicionais para 0,132 (z = 4,1 por permutação; de 0,151 a 0,082 com k de 4 a 8), valor próximo do obtido, numa análise exploratória, com efeitos fixos de UF no RLM-BC (0,127): a maior parte da dependência se dá entre UFs, o que dá respaldo à estrutura multinível do estudo, mas resta dependência dentro delas. Agrupar por região, em vez de UF, deixa o I em 0,405. Daí decorrem duas implicações. A validação cruzada com partições aleatórias tende a superestimar o desempenho fora da amostra quando os resíduos são espacialmente autocorrelacionados (Roberts et al., 2017), e uma validação por blocos espaciais fica proposta como análise de sensibilidade. O tratamento da dependência exige um desenho que a modele (efeitos regionais ou modelos espaciais), o que não altera o caráter associativo das conclusões.

### 2.9 Ressalvas de interpretação

- **Associação não é causalidade.** O desenho é observacional e transversal: os coeficientes descrevem associações condicionais, não efeitos causais. Uma afirmação causal exigiria outro desenho (painel com efeitos fixos, variáveis instrumentais, experimentos naturais).
- **Falácia ecológica.** Os dados são municipais e não autorizam inferências sobre indivíduos.
- **Desempenho preditivo.** R² calculado dentro da amostra mede ajuste, não capacidade de previsão. A capacidade preditiva é avaliada fora da amostra (validação cruzada e anos posteriores).
- **Importância de variáveis no *random forest*.** Não tem direção nem interpretação causal e é afetada por preditores correlacionados.
- **Dependência espacial.** Os resíduos são espacialmente autocorrelacionados (seção 2.8): erros-padrão e p-valores de modelos que supõem independência entre os municípios são otimistas.

---

## 3. Documentação técnica

### 3.1 Arquitetura

```
Navegador ──HTTPS──▶ Nginx (TLS, cabeçalhos, limite de requisições)
                        │  /app/*      painel (SPA React, nginx sem root; assets com cache imutável)
                        │  /api/*      10 req/s
                        │  /api/ml/*    1 req/s
                        ▼
                  FastAPI (uvicorn, usuário sem root)
                   ├─ api/        rotas (somente leitura) e cache das respostas
                   ├─ services/   consultas SQL parametrizadas → Polars
                   ├─ workers/    funções puras despachadas ao pool de processos
                   │               └─ pool Julia (1 processo): MixedModels.jl via juliacall
                   └─ machine_learning/  motores estatísticos (statsmodels, scikit-learn, MixedModels.jl)
                        │
                        ▼
                  PostgreSQL 17 (schema por migrações Alembic)
                        ▲
                  etl/ (linha de comando): carga dos dados e geração dos fatores
```

Princípios: E/S sempre assíncrona; trabalho de CPU sempre num *pool* de processos (contexto `forkserver`, uma thread de BLAS por worker, recriado se um worker morrer); o modelo multinível roda num *pool* próprio, de um processo, que carrega o Julia uma vez, na subida da API, com os pacotes pré-compilados na imagem (nada é instalado em tempo de execução); nenhum endpoint de escrita (a carga de dados só roda por linha de comando); tempos-limite em ordem crescente (banco 18 s < proxy 20 s < cliente 25 s).

### 3.2 Modelo de dados

| Tabela | Conteúdo |
|---|---|
| `dim_municipios` | Um registro por código IBGE (5.596 na base de 2010; municípios novos de 2022 entram sem mudança de schema), com o centroide do IBGE (latitude e longitude), base dos pesos espaciais |
| `dim_indicadores` | Catálogo dos indicadores (`etl/catalogo.py`): código, nome, definição e fonte |
| `fato_indicadores_brutos` | Observações em formato longo: município × indicador × ano |
| `dim_fatores_pca` | Os cinco fatores temáticos, as variáveis que os compõem e a interpretação (Tabela 6 do TCC) |
| `pca_ajuste` | Cada ajuste da PCA: ano dos dados, amostra, especificação dos temas (`tcc` ou uma variante, como `taxa_pea`), origem (`legado`, `recalculado` ou `projetado`) e, na projeção, o ajuste de base; um ajuste padrão por ano |
| `pca_fator_ajuste`, `pca_carga` | Variância explicada por fator; coeficientes do autovetor, média e desvio da padronização por indicador |
| `consolidado_modelagem` | Matriz de modelagem: os escores de um ajuste e a taxa de MVI do ano, por município |
| `rf_otimizacao` | Otimizações de hiperparâmetros do *random forest* gravadas pela CLI: espaço de busca, semente, hiperparâmetros escolhidos, desempenho otimista e estimado (CV aninhada), ranking; uma padrão por ano |

Dois indicadores de violência coexistem e não devem ser confundidos: `taxa_mvi`, a variável dependente (MVI por 100 mil habitantes, IPEA, 2008–2022), e `taxa_homicidios_datasus` (homicídios do DATASUS por 100 mil habitantes, só 2010).

O versionamento da PCA responde a uma escolha de método para 2022. Reajustar a PCA com os dados de 2022 produz fatores com cargas próprias, comparáveis com 2010 apenas quanto à estrutura. Projetar os dados de 2022 nas cargas e na padronização de 2010 mantém fixa a métrica dos fatores e permite comparar coeficientes entre os anos. As duas opções ficam disponíveis como ajustes distintos, e os modelos indicam qual ajuste usaram.

### 3.3 Estrutura do repositório

```
novos-fatores-violencia-letal/
├── backend/
│   ├── src/novos_fatores_violencia/
│   │   ├── api/               # rotas FastAPI (/api/dashboard, /api/ml, /api/pca, /api/meta), dependências e cache
│   │   ├── core/              # configuração, banco, pool de processos, erros HTTP, cache, logger
│   │   ├── services/          # consultas ao banco (SQL → Polars) e orquestração dos modelos
│   │   ├── workers/           # funções puras executadas no pool de processos
│   │   ├── machine_learning/  # motores: PCA temática, OLS com diagnósticos, multinível
│   │   ├── utils/             # testes estatísticos (Shapiro-Francia, Breusch-Pagan, VIF...)
│   │   ├── models/            # ORM SQLAlchemy (schema)
│   │   ├── schemas/           # contratos Pydantic da API
│   │   ├── etl/               # catálogo, fontes, cargas (COPY + upsert) e geração da PCA, por linha de comando
│   │   ├── dados_legado/      # dados versionados (parquet): base de 2010, série MVI 2008–2022, escores do TCC, centroides do IBGE
│   │   └── main.py
│   ├── migrations/            # migrações Alembic
│   ├── julia/                 # projeto Julia do multinível (Project.toml e Manifest.toml versionados)
│   ├── tests/                 # pytest, sem banco
│   ├── scripts/               # reproduzir_2010.sh e scripts manuais (precisam de banco ou rede)
│   ├── Dockerfile             # build multi-stage (Julia, dependências, runtime), debian-slim, usuário sem root
│   ├── pyproject.toml, uv.lock, requirements.txt
│   └── alembic.ini
├── frontend/                  # painel React + TypeScript + ECharts (src/core, src/shared, src/modules/painel)
├── infra/
│   ├── nginx/                 # nginx.conf, snippets, certificados locais (não versionados)
│   └── postgres/              # dump versionado e scripts de dump, restauração e schema
├── docs/
│   ├── diagnostico_e_roadmap.md   # o plano (fases e tarefas)
│   └── ESTADO_ATUAL.md            # o retrato verificado do projeto e o changelog
└── docker-compose.yml
```

### 3.4 Como reproduzir

**Pré-requisitos:** Docker com o plugin `compose`, [uv](https://docs.astral.sh/uv/) e Python 3.12.

1. **Variáveis de ambiente.** Crie um `.env` na raiz (não versionado) com `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DB_HOST` (`localhost` para rodar comandos no host), `DB_PORT` e, opcionalmente, `MAX_WORKERS_ML`, `EXPOR_DOCS`, `AQUECER_JULIA` (carrega o Julia na subida; padrão `true`) e `APP_BIND_IP`.
2. **Certificado TLS local.** Veja [`infra/nginx/certs/README.md`](infra/nginx/certs/README.md).
3. **Banco de dados.** Há dois caminhos, que levam ao mesmo resultado (schema e conteúdo idênticos, verificado):
   - **do zero, a partir dos dados versionados** (banco vazio):
     ```bash
     docker compose up -d postgres_db
     cd backend && uv sync && ./scripts/reproduzir_2010.sh && cd ..
     ```
     O script aplica as migrações, carrega o catálogo, os indicadores de 2010, a série de MVI de 2008 a 2022, os centroides municipais do IBGE e os escores da PCA do TCC (ajuste `legado_2010`, o padrão de 2010) e recalcula a PCA de 2010 pelo pipeline (ajuste `pca_2010`). Cada passo é idempotente e informa quantas linhas inseriu ou alterou;
   - **a partir do dump versionado:**
     ```bash
     ./infra/postgres/restaurar_banco.sh        # sobe o postgres e restaura o dump mais recente
     cd backend && uv sync && uv run alembic upgrade head && cd ..
     ```
     Um banco criado antes das migrações deve ser marcado uma vez com `uv run alembic stamp 0001` antes do `upgrade`.
4. **Aplicação.**
   ```bash
   docker compose up -d --build
   ```
   O painel fica em `https://localhost:8444/app/` (a raiz redireciona para ele), a API em `https://localhost:8444/api` e a documentação interativa em `https://localhost:8444/api/docs` (com `EXPOR_DOCS=true`). Filtros e abas ficam na URL: um link reproduz a tela.

### 3.5 Desenvolvimento

```bash
cd backend
uv sync                                         # ambiente idêntico ao uv.lock
uv run pytest                                   # 232 testes, sem banco (os marcados `julia` se pulam sem o Julia)
uv run ruff check src tests scripts migrations  # estilo
uv run mypy src/novos_fatores_violencia         # tipagem estrita
```

O modelo multinível, fora da imagem, precisa do Julia 1.12 e do projeto `backend/julia` instanciado uma vez (cerca de 75 s de pré-compilação):

```bash
juliaup add 1.12.6
julia +1.12.6 --project=julia -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
```

O worker usa o `julia` do PATH e esse projeto (ou `PYTHON_JULIACALL_EXE` e `PYTHON_JULIACALL_PROJECT`, juntos), sem o gerenciador de pacotes do juliacall: nada é resolvido nem instalado em tempo de execução.

O painel (Node 22):

```bash
cd frontend
npm ci                                            # pelo package-lock.json versionado
npm run dev                                       # http://localhost:5173/app/, com /api repassado à stack local
npm run lint && npm run typecheck && npm run build
npm run malha                                     # regenera a malha do mapa a partir do shapefile do IBGE (dados_geo/, fora do git)
```

A malha municipal do mapa é a de 2024 do IBGE, simplificada com o mapshaper a 1% dos vértices. A simplificação é topológica: cada fronteira entre dois municípios é simplificada uma vez só, sem frestas nem sobreposições. O arquivo é um TopoJSON de 1,94 MB (643 kB com gzip) versionado no frontend. O script confere o sha256 do shapefile de entrada e valida a saída: 5.571 municípios, sem as duas Áreas Operacionais das lagoas gaúchas.

No painel, cada consulta leva todos os parâmetros na chave do TanStack Query e repassa o `signal` ao axios: trocar um filtro cancela a requisição anterior, e cada resultado volta com os parâmetros com que foi pedido, que são os que rotulam a tela (nenhum gráfico mostra dado de um filtro com o título de outro).

Mudanças no schema são feitas só por migração (`uv run alembic revision -m "..."`, `upgrade` e `downgrade` escritos à mão, conferidos com `uv run alembic check`). Depois de migrar, `./infra/postgres/gerar_schema.sh` atualiza o schema de referência em `.claude/schemas/schema.sql`; depois de mudar dados, `./infra/postgres/gerar_dump.sh` gera um novo dump (apague o anterior). Depois de uma carga de dados, reinicie o backend para esvaziar o cache.

Cargas avulsas: `uv run python -m novos_fatores_violencia.etl.carregar --catalogo --fonte <nome>` (as fontes estão em `etl/fontes.py`; `--help` lista as disponíveis). Um ano novo entra como uma fonte nova nesse módulo, e indicadores novos entram antes no catálogo.

Centroides municipais: `uv run python -m novos_fatores_violencia.etl.carga_centroides` grava em `dim_municipios` os centroides de `dados_legado/centroides_municipios_ibge.parquet`. O parquet vem da API de malhas do IBGE e só precisa ser baixado de novo se a malha mudar (`uv run python scripts/baixar_centroides_ibge_manual.py`, que exige rede).

PCA de um ano: `uv run python -m novos_fatores_violencia.etl.gerar_fatores --ano <N>` ajusta a PCA na amostra do ano (ajuste `pca_<N>`); com `--projetar-com pca_2010`, projeta o ano nos componentes e na padronização de 2010 (`pca_<N>_proj2010`). `--especificacao taxa_pea` usa a variante do fator Emprego (`pca_<N>_taxa_pea`); a projeção herda a especificação da base. `--padrao` torna o ajuste o padrão do ano, e `--substituir` refaz um ajuste existente. Tudo é gravado numa transação.

Otimização do *random forest*: `uv run python -m novos_fatores_violencia.etl.otimizar_random_forest --ano <N> [--especificacao] [--n-iter 200] [--semente 42] [--padrao]` faz a busca aleatória com validação cruzada aninhada, repartida entre os workers do pool (cerca de 8 a 13 minutos com 200 configurações), e grava o resultado em `rf_otimizacao`. A API usa a otimização padrão do ano quando o pedido escolhe `"hiperparametros": "otimizado"`.

### 3.6 Endpoints atuais

| Método e rota | Descrição |
|---|---|
| `GET /api/health` | Saúde da API e do banco (503 sem banco) |
| `GET /api/dashboard/lista-indicadores` | Metadados dos indicadores |
| `GET /api/dashboard/agregar-indicador` | Indicadores por município, UF ou região, com população mínima e ano |
| `GET /api/dashboard/comparar-indicadores` | Dois indicadores lado a lado (base do gráfico de dispersão), com normalização opcional |
| `GET /api/dashboard/estatisticas-indicador` | Resumo de cinco números, média e variância por UF ou região (base dos boxplots) |
| `GET /api/dashboard/mapa-indicador` | Um indicador em cada município (código IBGE, valor e população do ano, se houver): base do mapa coroplético |
| `GET /api/meta/anos` | Anos com dados: número de indicadores, presença da taxa de MVI e ajustes da PCA disponíveis (é por aqui que o painel descobre 2022) |
| `GET /api/pca/ajustes` | Ajustes da PCA gravados: ano, origem, amostra e ajuste padrão |
| `GET /api/pca/ajustes/{cod}` | Um ajuste com a variância explicada por fator e os coeficientes, cargas fatoriais, médias e desvios por indicador |
| `GET /api/pca/ajustes/{cod}/diagnostico` | VIF (usual e sem intercepto) e correlações de Pearson das 18 variáveis e dos 5 fatores, na amostra do ajuste |
| `POST /api/ml/regressao-linear` | OLS sobre os fatores da PCA, com transformação de y, covariância robusta, diagnósticos, IC 95%, AME na escala da taxa, replicação da Tabela 10, I de Moran dos resíduos e da taxa, observado × previsto e ressalvas; `ajuste_pca` escolhe o ajuste (padrão: o do ano) e `k_vizinhos`, os pesos espaciais (padrão: 5) |
| `POST /api/ml/regressao-multinivel` | Modelo linear misto (MixedModels.jl, REML) sobre os fatores da PCA, municípios agrupados por UF, por região ou, com três níveis, por UF e região; qualquer subconjunto dos fatores com inclinação aleatória; padrão = RLMM-BC do TCC. Efeitos fixos com IC, componentes de variância, BLUPs por grupo com IC, ICC dos modelos nulo e final, R² de Nakagawa, AME na escala da taxa, replicação da Tabela 10, diagnósticos de nível 1 e 2, I de Moran dos resíduos, validação cruzada nas partições comuns (com e sem o efeito do grupo) e observado × previsto |
| `POST /api/ml/random-forest` | *Random forest* sobre os fatores de um ajuste, com hiperparâmetros do TCC (padrão), de uma otimização gravada ou informados: partição 94/6 do TCC, desempenho dentro e fora da amostra, importância por impureza e por permutação, dependência parcial (PDP), validação temporal, I de Moran dos resíduos fora da amostra e observado × previsto |
| `GET /api/ml/random-forest/otimizacoes[/{cod}]` | Otimizações gravadas pela CLI, com o detalhe da CV aninhada e o ranking das configurações |
| `POST /api/ml/selecao-variaveis` | Seleção de k indicadores com VIF ≤ limite (exaustiva, *forward*, *backward* ou substituição), ranking pelo critério (padrão: RMSE fora da amostra), OLS completo da melhor combinação e avaliação aninhada opcional |
| `POST /api/ml/comparacao-modelos` | RLM, Log-RLM, RLM-BC, *random forest* do TCC e o multinível (do TCC e só com intercepto aleatório, no processo do Julia, em paralelo aos demais) nas mesmas partições 5×3, com PCA, padronização e λ ajustados no treino; métricas dentro e fora da amostra e observado × previsto fora da amostra, por especificação da PCA |

### 3.7 Mudanças de stack em relação ao legado

| Legado | Este projeto |
|---|---|
| Python 3.11, NumPy 1.26 | Python 3.12, NumPy 2.5 |
| pandas | Polars |
| arquivos `.parquet` intermediários | PostgreSQL 17 + Alembic; carga por `COPY` com upsert idempotente |
| `statsmodels.formula` (DataFrame do pandas) | `statsmodels.api` (arrays NumPy) |
| `MixedLM` (statsmodels) | MixedModels.jl 5.14 (Julia 1.12) via juliacall, num *pool* de processo dedicado; o `MixedLM` fica como referência nos testes |
| `statstests` | Shapiro-Francia reimplementado com SciPy, testado contra o `statstests` |
| matplotlib + seaborn | Painel React 19 + TypeScript + Vite + ECharts, com paleta validada para daltonismo e contraste |

---

## 4. Referências

- Cliff, A. D.; Ord, J. K. 1981. *Spatial processes: models & applications*. Londres: Pion.
- Johnson, P. C. D. 2014. Extension of Nakagawa & Schielzeth's R²GLMM to random slopes models. *Methods in Ecology and Evolution* 5(9): 944–946.
- Kellstedt, P. M.; Whitten, G. D. 2018. *The fundamentals of political science research*. Cambridge University Press.
- Nakagawa, S.; Schielzeth, H. 2013. A general and simple method for obtaining R² from generalized linear mixed-effects models. *Methods in Ecology and Evolution* 4(2): 133–142.
- Ribeiro, E.; Cano, I. 2016. Vitimização letal e desigualdade no Brasil: evidências em nível municipal. *Civitas* 16(2): 285–305.
- Roberts, D. R. et al. 2017. Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40(8): 913–929.
- Castellucci, L. V.; Silva, É. M. 2025. *Fatores socioeconômicos da Violência Letal Urbana: uma análise multinível e de aprendizado de máquina em municípios brasileiros*. Trabalho de Conclusão de Curso (Especialização em Data Science & Analytics), USP/ESALQ.
