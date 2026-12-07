"""
Ressalvas de interpretação que acompanham as respostas dos modelos (CLAUDE.md, "Rigor
metodológico"). Ficam num lugar só para o texto ser o mesmo em todos os modelos.
"""

from typing import Final

RESSALVAS_GERAIS: Final[tuple[str, ...]] = (
    "Associação não é causalidade: os coeficientes descrevem como a taxa varia entre "
    "municípios com fatores diferentes, não o efeito de mudar um fator.",
    "A unidade de análise é o município: os resultados não autorizam inferência sobre "
    "indivíduos (falácia ecológica).",
    "Métricas calculadas na própria amostra do ajuste medem aderência, não desempenho "
    "preditivo; para comparar modelos, use a validação cruzada.",
)

RESSALVA_REVERSAO: Final = (
    "Com ln, log10 ou Box-Cox, o ŷ na escala da taxa é a reversão direta da previsão "
    "transformada: estima a mediana condicional, não a média. O efeito marginal médio "
    "(AME) é calculado nessa escala e trata o λ da Box-Cox como fixo."
)

RESSALVA_MORAN: Final = (
    "O I de Moran usa os k vizinhos mais próximos entre os municípios da amostra "
    "(centroides do IBGE), não a contiguidade: onde há poucos municípios grandes, como no "
    "Norte, um 'vizinho' pode estar a mais de mil quilômetros. Autocorrelação significativa "
    "nos resíduos indica dependência espacial não modelada: os erros-padrão e p-valores "
    "ficam otimistas, e os coeficientes podem absorver processos regionais. Tratá-la exige "
    "outro desenho (efeitos regionais ou modelo espacial), e a leitura continua sendo de "
    "associação."
)

RESSALVA_REPLICACAO_TCC: Final = (
    "A replicação do TCC aplica a inversa da transformação a cada coeficiente isoladamente "
    "(Tabela 10 do estudo). No intercepto, é o ŷ com todos os fatores em zero; nas "
    "inclinações, não é efeito na escala da taxa, que depende do nível de ŷ: use o AME."
)
