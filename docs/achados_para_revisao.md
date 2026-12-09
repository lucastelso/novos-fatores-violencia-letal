# Achados para a revisão da pesquisa

Registro dos resultados obtidos ao reproduzir e estender o estudo de 2010 (`ESTUDO_2010.pdf`), separados entre os que **corroboram** a pesquisa original e os que **apontam problemas** nela. Serve de roteiro para a revisão: cada item diz o que foi encontrado, com que número, o que isso muda na leitura do estudo e onde verificar.

**Como este arquivo é mantido.** Cada sessão de desenvolvimento que produzir um resultado novo (confirmação ou problema) acrescenta uma entrada aqui, na seção certa, com data, e registra a linha correspondente no [registro cronológico](#4-registro-cronológico) no fim. Nada entra sem ter sido verificado; o que for hipótese vai marcado como **(não verificado)**. Os detalhes técnicos continuam em [`ESTADO_ATUAL.md`](ESTADO_ATUAL.md) (as referências `§` apontam para ele).

**Convenções.**
- **Gravidade**, nos problemas, é o efeito sobre as conclusões do estudo: *alta* (muda uma conclusão ou um número de destaque), *média* (muda a interpretação ou a precisão de um resultado), *baixa* (a conclusão se mantém).
- **Status:** *verificado* (reproduzido em código e coberto por teste, ou conferido contra o PDF ou o notebook), *exploratório* (calculado em script, sem teste) ou *não verificado*.
- Todos os números são de 2010, 282 municípios com 100 mil habitantes ou mais, salvo indicação contrária. Coeficientes e R² vêm do ajuste `legado_2010` (os escores do TCC), a menos que o texto diga outro ajuste.

**Associação não é causalidade, e município não é indivíduo.** Nada abaixo, nos dois sentidos, autoriza leitura causal ou inferência sobre indivíduos.

---

## 1. Achados que corroboram a pesquisa

| ID | Achado | Evidência | Onde |
|---|---|---|---|
| **A1** | A amostra e a variável dependente do estudo se reproduzem | n = 282 (283 municípios com 100 mil habitantes ou mais, menos Moji das Cruzes, sem taxa); a `TAXA_2010` é a MVI do IPEA e é idêntica ao Y do TCC (|Δ| = 0) | §3.3, §3.4, §4.6 |
| **A2** | A PCA temática de 2010 se reproduz, mesmo com Polars e outra versão do scikit-learn | Escores com |Δ| < 2×10⁻⁴ e correlação > 1 − 10⁻⁹; variância explicada (Tabela 5) com diferença ≤ 0,005 ponto percentual; cargas (Tabela 6) com diferença ≤ 5×10⁻⁴; VIF dos fatores (Tabela 7) reproduzido | §4.2, `tests/test_pca.py` |
| **A3** | O OLS reproduz o estudo | R² = 0,2118 e coeficientes do notebook em 10⁻⁴; λ da Box-Cox = 0,2138; Tabela 8 (Shapiro-Wilk e Breusch-Pagan) e MSE e RMSE da Tabela 9 reproduzidos | §4.3, §4.6, `tests/test_regression_models.py` |
| **A4** | A Tabela 10 (coeficientes "normalizados") foi calculada de forma coerente e está correta como cálculo | É `inv_boxcox(β, λ) − 1` por coeficiente, e bate nas três casas com o PDF para o RLM-BC e o RLMM-BC. A divergência entre o readme e o notebook do legado era só essa transformação | §4.6 (a leitura dos números é o problema **B7**) |
| **A5** | O Random Forest do TCC é reproduzido exatamente | Com os hiperparâmetros do pickle, o scikit-learn 1.9 reproduz as previsões (|Δ| < 10⁻¹³), o R² de teste (0,4296), as importâncias (Tabela 11, dentro de ±0,05 ponto percentual) e a Figura 20 | §4.5, `tests/test_random_forest.py` |
| **A6** | O RF tem importâncias equilibradas, como o estudo afirma | Por permutação, fora da amostra, de 0,046 (População) a 0,077 (Pobreza e Desigualdade), com desvios da mesma ordem: nenhum fator domina. A ordem entre os fatores é incerta | §4.5 |
| **A7** | O teste de Shapiro-Francia usado no estudo era o correto; o do código novo estava errado, não o estudo | O `statstests` 1.0.9 do legado (Royston) é reproduzido pelo código corrigido. A versão defeituosa do projeto novo inverteria a conclusão a 5% nos três casos, o que o estudo não sofreu | §4.3 |
| **A8** | A escolha da Box-Cox tem apoio na normalidade dos resíduos | Sem transformação, o Shapiro-Francia dá p = 1,4×10⁻¹⁰; com Box-Cox, p = 0,044 (Shapiro-Wilk do PDF: 0,991, p = 0,102). Atenção: o apoio é à normalidade, não ao desempenho (ver **B6**) | §4.3, Tabela 8 do PDF |
| **A9** | O ICC do modelo nulo e do final bate com o PDF | Nulo: 0,6635 de 1,8958 (35%); final: 0,5525 de 1,5232 (36%); o PDF dá 0,664 de 1,896 e 0,553 de 1,524. Reproduzido pelo código novo (MixedModels.jl) em 08/12 | §4.4, `tests/test_multinivel.py` |
| **A10** | A conclusão de que a PCA era necessária se sustenta | Com o VIF usual (com intercepto), 12 das 18 variáveis brutas continuam acima de 10 (por exemplo, populações ≈ 7.000 e 5.400, proporções de pobreza de 64 a 269) | §4.2 (a magnitude do VIF é o problema **B10**) |
| **A11** | O sinal negativo do fator Emprego resiste à troca do construto | Com a taxa de atividade no lugar da PEA absoluta, β = −4,77 (IC 95% de −8,27 a −1,27; p = 0,0076); no TCC, −10,84 (p = 4×10⁻⁵). Fica mais fraco, mas não some. Regressão linear sem transformação, HC3 | exploratório (07/12), ver **B4** |
| **A13** | O RLMM-BC do estudo é reproduzido integralmente, com outro motor (MixedModels.jl) | Efeitos fixos (5,293; −0,098; 0,173; −0,157; −0,928; 0,583), Σ (0,553; −0,012; 0,040), σ² (0,9707) e log-verossimilhança REML (−425,6082) do notebook; nível 1 (Shapiro-Francia W' = 0,9447; Breusch-Pagan 0,620, p = 0,431) e BLUPs (Shapiro-Wilk p = 0,160 no intercepto, 0,071 no Emprego); Tabela 9 (corr² 0,6173; RMSE 14,385 contra 14,39) e Tabela 10. Infraestrutura (p = 0,014) e Educação (p = 0,003) significativas só no multinível, como o estudo afirma. Os erros-padrão do GLS são até 10% menores que os do statsmodels (Hessiana), sem mudar as conclusões a 5% | §4.4 |
| **A14** | O agrupamento por UF tem respaldo: a UF concentra a variação e a dependência espacial | ICC 0,36; o intercepto aleatório de UF leva o I de Moran dos resíduos de 0,46 (RLM-BC) para 0,13, e é por ele que o multinível prevê melhor fora da amostra (**B12**). Por região (5 grupos), o I residual fica em 0,41 e o R² fora da amostra cai para 0,18 | §4.4 |
| **A12** | A "validação temporal" do TCC (Figura 20) é reproduzida | 2010: 0,706; 2011: 0,683; 2012: 0,645; 2016: 0,603; 2019: 0,287; 2022: −0,009. O número está certo; a leitura é o problema **B8** | §4.5 |

---

## 2. Achados que apontam problemas na pesquisa

Ordenados por gravidade.

### Gravidade alta

**B1. Os dois números de destaque (R² ≈ 0,617 e R² ≈ 0,683) não são comparáveis.** *Verificado.*
- O 0,617 do RLMM-BC é corr²(y, ŷ) com ŷ condicional (inclui os efeitos aleatórios de cada UF), revertido da Box-Cox, **dentro da amostra**. Os R² de Nakagawa do mesmo modelo são 0,213 (marginal) e 0,517 (condicional).
- O 0,683 do RF é o R² do modelo contra a `TAXA_2011`, com 94% dos municípios no treino. O R² de teste real é 0,430, nos 17 municípios.
- **Implicação:** a afirmação de que o RF supera o multinível compara métricas, alvos e partições diferentes. §4.6.

**B2. O desempenho fora da amostra é muito menor que o reportado, e o RF do TCC perde a vantagem.** *Verificado.*

Validação comum (RepeatedKFold 5×3, semente 42; PCA, padronização e λ ajustados só no treino de cada fold):

| Modelo | R² dentro da amostra | R² fora da amostra (média ± dp dos 15 folds) | RMSE fora |
|---|---|---|---|
| RLM | 0,212 | 0,110 ± 0,122 | 20,89 |
| Log-RLM | 0,149 | −0,906 ± 2,641 | 26,65 |
| RLM-BC | 0,176 | −0,121 ± 0,597 | 22,81 |
| RF (hiperparâmetros do TCC) | 0,734 | 0,221 ± 0,070 | 19,60 |

- O RF cai de 0,734 para 0,221, em linha com o R² de CV armazenado no pickle (0,249). No legado, a PCA, a padronização, o λ e a busca de hiperparâmetros usaram a amostra inteira, e o RF foi escolhido pelo melhor R² **do conjunto de teste** (§4.7).
- O R² do estudo tem de ser lido como aderência, não como capacidade de previsão. A diferença entre os modelos fora da amostra (0,11 a 0,22) é pequena diante do desvio entre folds. §4.6, §4.7.

**B3. Os resíduos são espacialmente dependentes: o pressuposto de erros independentes não se sustenta.** *Verificado (07/12).*
- A taxa de MVI é fortemente aglomerada: I de Moran = 0,569 (k = 5 vizinhos mais próximos pelos centroides do IBGE).
- Os cinco fatores quase não reduzem essa estrutura: I dos resíduos do RLM-BC = 0,460 (z = 14,1; p < 10⁻⁴⁰); RLM, 0,488. Estável para k de 4 a 8 (de 0,49 a 0,38). Resíduos fora da amostra do RF: 0,385.
- **Implicação:** erros-padrão e p-valores das Tabelas 8 a 10 são otimistas; o HC3 trata heterocedasticidade, não dependência. A validação cruzada com folds aleatórios também tende a ser otimista, porque vizinhos caem no treino e no teste (efeito não medido: ver **C3**).
- *Verificado (08/12):* no RLMM-BC, o I dos resíduos condicionais é 0,132 (z por permutação 4,1; p = 0,001; de 0,151 a 0,082 com k de 4 a 8): o intercepto aleatório de UF absorve a maior parte da dependência, mas não toda (**A14**).
- *Exploratório:* com efeitos fixos de UF, o I dos resíduos cai para 0,127 (z = 6,2; ainda significativo) e o R² (escala Box-Cox) sobe de 0,229 para 0,584. A maior parte da dependência está entre UFs, o que respalda a escolha do multinível, mas resta dependência dentro delas. A vizinhança é kNN, não contiguidade, porque a amostra são municípios grandes e esparsos (distância mediana ao vizinho de 59 km; máxima de 1.449 km). §4.10.

**B4. O coeficiente de População, "um dos maiores efeitos" do estudo, depende do construto do fator Emprego.** *Exploratório (07/12).*
- O fator Emprego do TCC mistura, com pesos iguais, a PEA absoluta (uma contagem, de 38.823 a 5.998.740) e a taxa de desocupação, que quase não se correlacionam (r = −0,004). Ele carrega o tamanho do município: r = 0,695 com o fator População.
- Trocando a PEA absoluta pela taxa de atividade (PEA / população total × 100; ajuste `pca_2010_taxa_pea`), r(Emprego, População) cai para 0,038, e a regressão linear (HC3) muda:

| Fator | TCC (`pca_2010`) | `taxa_pea` |
|---|---|---|
| População | 6,04 (p = 0,029) | **0,51 (p = 0,84)** |
| Emprego | −10,84 (p = 4×10⁻⁵) | −4,77 (p = 0,0076) |
| Educação | −2,05 (p = 0,086) | −1,35 (p = 0,28) |
| Infraestrutura | 0,66 (p = 0,66) | 1,60 (p = 0,31) |
| Pobreza e Desigualdade | 1,17 (p = 0,44) | 2,06 (p = 0,25) |
| R² | 0,2118 | 0,1704 |

- **Implicação:** o efeito atribuído a População e o tamanho do coeficiente de Emprego se devem, em boa parte, à colinearidade entre dois fatores que medem tamanho. Mais ainda: no TCC, só Emprego e População têm p < 0,05, e o efeito "redutor" da Educação não é significativo nem no TCC (p = 0,086 na RLM com HC3, **p-valor da Box-Cox não verificado**).
- O custo: a variante tem R² um pouco menor (0,170) e desloca a colinearidade para Pobreza e Desigualdade (VIF de 4,58 para 5,07; r com Emprego de −0,405 para −0,762). Fora da amostra, a OLS piora (0,076 contra 0,110) e o RF fica igual: o tamanho tinha valor preditivo linear, o que é associação, não validação do construto.
- O denominador ideal seria a população em idade ativa (18+); não está no banco. Os p-valores citados são de RLM sem transformação; o equivalente na Box-Cox ainda não foi extraído. §4.2.

**B5. São Paulo domina a estimação e derruba os modelos transformados.** *Verificado.*
- Distância de Cook = 1,09 (limiar usual 4/n = 0,014; alavancagem 0,653). Sem ele, o β de População vai de 6,04 para 8,38 e o R² de 0,2118 para 0,2202 (mesmos sinais).
- O fator População fica perto de 27 desvios-padrão da média quando São Paulo está no teste: a reversão exponencial (Log e Box-Cox) prevê de 257 a 448 por 100 mil, contra 14,8 observadas. É a origem dos R² negativos de B2.
- **Implicação:** a cauda do fator População (de −0,47 a 18,5; mediana −0,31) precisa de tratamento ou, no mínimo, de relato. §4.6. *Decisão pendente:* **D2**.

**B12. O desempenho do multinível vem da UF, não dos fatores; fora da amostra, ele supera o RF, o inverso da conclusão do estudo.** *Verificado (08/12).*
- Dentro da amostra, o "pseudo-R² 0,617" usa o ŷ condicional, que soma o efeito estimado de cada UF. Só com os efeitos fixos (os cinco fatores), o R² na escala da taxa é 0,066; o R² de Nakagawa marginal é 0,215, contra 0,513 do condicional.
- Fora da amostra (mesmas partições 5×3 dos outros modelos; λ e modelo ajustados no treino; a UF ausente do treino recebe só os efeitos fixos), o RLMM-BC tem R² de 0,394 ± 0,152 com o BLUP da UF (0,465 ± 0,058 sem a inclinação aleatória), contra 0,221 do RF do TCC e 0,110 da RLM. Só com os efeitos fixos, −0,051: pior que a média do fold.
- **Implicação:** a afirmação de que o RF foi "o mais performático, seguido do RLMM-BC" se inverte quando os modelos são medidos fora da amostra, mas a comparação continua desigual: o multinível recebe a UF, e o RF não. O que a pesquisa captura melhor é a diferença entre UFs; os cinco fatores socioeconômicos, sozinhos, explicam pouco da variação entre municípios. Leitura de associação: a UF resume processos regionais não medidos (mercados ilícitos, políticas estaduais de segurança, registro), e o modelo não diz quais. *Atualização (08–09/12, C5):* na comparação comum, com a PCA também reajustada no treino de cada partição, o RLMM-BC fica em 0,339 ± 0,256 e a versão só com intercepto aleatório, em 0,442 ± 0,055; a ordem (multinível acima do RF, 0,221) se mantém. §4.4.

**B15. Mais estrutura aleatória não melhora o multinível: duas inclinações aleatórias sobreajustam, e o 3º nível (região) quase não acrescenta.** *Verificado (09/12).*
- Com as inclinações de Emprego e Educação por UF, o ajuste é singular (correlação estimada de −0,981 entre as duas inclinações; −0,986 com 3 níveis) e o R² fora da amostra cai para −0,015 ± 1,165 (empilhado 0,102), contra 0,394 com uma inclinação e 0,465 só com o intercepto. O ajuste dentro da amostra melhora (corr² 0,637 contra 0,617): sinal clássico de sobreajuste.
- Com 3 níveis (UF dentro da região), a região tem 6,7% da variância no modelo nulo e 4,4% no final; o R² fora fica em 0,381 ± 0,187 (0,463 ± 0,060 só com interceptos), o I de Moran dos resíduos em 0,134.
- **Implicação:** reforça a D7 (o modelo só com o intercepto aleatório de UF é o mais estável) e confirma que a variação regional relevante está nas UFs. Com 27 UFs (cinco com um ou dois municípios), a estrutura aleatória comporta pouco além do intercepto. §4.4.

### Gravidade média

**B13. A inclinação aleatória do fator Emprego por UF não se sustenta.** *Verificado (08/12).*
- Variância da inclinação 0,040 (contra 0,553 do intercepto), estimada com 27 UFs, cinco delas com um ou dois municípios. Tirá-la quase não muda o ajuste (corr² 0,617 → 0,605) e melhora a previsão fora da amostra (0,394 ± 0,152 → 0,465 ± 0,058).
- O próprio PDF registra que não há "evidência de que esse fator tenha um efeito diferente por Estado" e manteve o termo. Teste da razão de verossimilhança na fronteira **não feito**. *Decisão pendente:* **D7**. §4.4.

**B6. O R² da Tabela 9 mistura escalas, e as transformações pioram o ajuste na escala da taxa.** *Verificado.*
- O MSE e o RMSE de Log-RLM e RLM-BC estão na escala da taxa (previsões revertidas), mas o R² da tabela (0,212; 0,218; 0,229) é o da escala transformada.
- Na escala da taxa, o R² dentro da amostra é 0,2118 (RLM), 0,1489 (Log-RLM) e 0,1757 (RLM-BC), e o MSE é maior nos modelos transformados (400,89 contra 419,25 e 432,87).
- **Implicação:** a Box-Cox se justifica pela normalidade dos resíduos (**A8**), não pelo ajuste nem pela previsão. Fora da amostra, ela é pior que a RLM sem transformação (−0,121 contra 0,110; **B2**), em boa parte por São Paulo (**B5**). §4.6.

**B7. Os coeficientes "normalizados" da Tabela 10 não são efeitos na escala original.** *Verificado.*
- `inv_boxcox(β, λ) − 1` aplicado a cada coeficiente é, no intercepto, o ŷ com todos os fatores em zero. Nas inclinações, não é o efeito do fator, porque a inversa da Box-Cox não é linear: o efeito depende do nível de ŷ.
- **Implicação:** as magnitudes da Tabela 10 não respaldam frases como "o fator X aumenta a taxa em N". O efeito marginal médio (AME, na escala da taxa, com erro-padrão pelo método delta) é calculado pela API; o dashboard mostra o β transformado com IC 95%, o AME e uma coluna "replicação TCC". Ainda falta conferir, por fator, em que medida AME e Tabela 10 divergem **(não verificado)**. §4.6.

**B8. A "validação temporal" do RF mede persistência, não previsão.** *Verificado.*
- O mesmo modelo "prevê" 2008 (R² = 0,640) e 2009 (0,636), anos anteriores aos dados, quase tão bem quanto 2011 (0,683). Os municípios e o X (2010) são os mesmos: o R² contra outros anos reflete a estabilidade da taxa de cada município.
- A queda depois de 2018 (2019: 0,287; 2020: −0,028; 2022: −0,009) coincide com a mudança do nível e da distribuição das taxas. Se é mudança de registro ou real, **não foi verificado**. §4.5.

**B9. A otimização de hiperparâmetros do RF não melhora nada; o teto é ≈ 0,22.** *Verificado.*
- Busca aleatória com validação cruzada aninhada (200 configurações; PCA reajustada no treino de cada fold externo): R² = 0,217 ± 0,045, igual ao do RF do TCC fora da amostra. As cinco melhores configurações vão de RMSE 19,408 a 19,437, e cada fold externo escolheu uma diferente: a superfície é plana.
- **Implicação:** com estes cinco fatores, o 0,683 nunca dependeu dos hiperparâmetros; o que mudou foi a métrica e a amostra (**B1**, **B2**). §4.5.

### Gravidade baixa

**B14. Os p-valores e as linhas de variância do RLMM-BC na Tabela 10 não batem com o notebook.** *Verificado (08/12).*
- PDF: Pobreza 0,38; Infraestrutura 0,01; Educação 0,01. Notebook (célula 17), com o mesmo ajuste: 0,207; 0,017; 0,003. As linhas "Group Var. 0,127", "Group x Emprego cov. 0,078" e "Emprego Var. 0,073" não são as variâncias (0,553; −0,012; 0,040); as duas últimas são os erros-padrão do notebook. A origem de 0,38 e 0,127 não foi identificada.
- O texto da p. 25 cita "Shapiro-Wilk de 0,949, p = 0,160" para o nível 2: o W é o dos resíduos de nível 1 (p ≈ 0) e o p é o dos BLUPs de intercepto (W = 0,945).
- **Implicação:** as conclusões a 5% não mudam; os números da tabela devem ser trocados pelos do ajuste. §4.4.

**B10. O VIF da Tabela 4 foi calculado sem intercepto.** *Verificado.*
- O worker reproduz as 18 linhas assim (de 8.324,28 a 8,15). Com o VIF usual, as variáveis de infraestrutura ficam abaixo de 10: energia elétrica 5,1 (contra 4.283,77 na tabela), coleta de lixo 2,7, água encanada 3,9, rede de esgoto 2,3.
- **Implicação:** a colinearidade severa atribuída a elas é artefato da fórmula. A conclusão (a PCA era necessária, **A10**) se mantém, mas a magnitude não. §4.2.

**B11. O sinal dos fatores depende da versão do scikit-learn.** *Verificado.*
- O sinal de um componente principal não é identificado. Entre a 1.5.2 (TCC) e a 1.9.0, o fator Emprego, cujos dois coeficientes são ±1/√2, saiu com o sinal oposto, e a inversão manual do TCC passou a produzir o fator ao contrário.
- **Tratamento:** cada fator tem uma variável âncora de coeficiente positivo (`ANCORAS_SINAL`). Reproduz a orientação do estudo em qualquer versão. §4.2.

---

## 3. Para a sua decisão ou verificação

Itens que dependem de uma escolha do autor ou de um dado que ainda não está no banco.

| ID | Pendência | Ligada a |
|---|---|---|
| **D1** | Especificação padrão da PCA de 2010: `tcc` (a do estudo) ou `taxa_pea` | B4 |
| **D2** | São Paulo e a cauda do fator População: log da população antes da PCA, modelo robusto ou só reportar | B5 |
| **D3** | Moji das Cruzes fica fora por ter todas as taxas nulas; a causa não foi verificada (hipótese: grafia Moji/Mogi na junção com a fonte) | A1 |
| **D4** | Referência canônica de 2010 e definição de Y (a série 2008–2022 do IPEA foi adotada) | A1, B1 |
| **D5** | Se a validação comum ganha uma CV por blocos espaciais (por UF), como sensibilidade (roadmap 4.12) | B3 |
| **D6** | Modelos que tratem a dependência espacial (efeitos regionais, defasagem ou erro espacial) | B3 |
| **C1** | Extrair, na Box-Cox, os p-valores e os AME por fator, e compará-los com a Tabela 10, para confirmar o alcance de B4 e B7 | B4, B7 |
| ~~**C2**~~ | ~~Rodar o RLMM-BC com o código novo (Etapa 5) e checar a dependência espacial dos resíduos condicionais~~ **Feito em 08/12** | A13, A14, B3, B12 |
| ~~**C5**~~ | ~~Multinível na validação comum, com a PCA reajustada em cada fold (roadmap 4.8b)~~ **Feito em 08–09/12** | B12 |
| **D7** | Especificação do multinível: manter a inclinação aleatória do Emprego (a do estudo) ou só o intercepto aleatório (roadmap 4.13) | B13, B15 |
| **C3** | Medir quanto a CV aleatória superestima o desempenho em relação à CV por blocos espaciais | B3 |
| **C4** | Se a queda das taxas depois de 2018 é mudança de registro ou real | B8 |

---

## 4. Registro cronológico

| Data | Achados | Origem |
|---|---|---|
| 2026-12-06 | A1, A2, A3, A4, A5, A6, A7, A8, A9, A10, A12; B1, B2, B5, B6, B7, B8, B9, B10, B11 | Etapas 1 a 4 (confronto com o PDF, PCA, OLS, validação comum, RF, otimização) |
| 2026-12-07 | B3 (I de Moran), B4 e A11 (coeficientes por especificação da PCA) | Etapa 4, fim (`feat/autocorrelacao-espacial`) e uma regressão exploratória |
| 2026-12-08 | A9 (atualizado), A13, A14; B3 (atualizado), B12, B13, B14; C2 feito; C5 e D7 | Etapa 5 (`feat/multinivel`): RLMM-BC com o MixedModels.jl |
| 2026-12-09 | B12 (atualizado), B15; C5 feito | `feat/painel-v2`: multinível na comparação comum, 3 níveis e várias inclinações |
