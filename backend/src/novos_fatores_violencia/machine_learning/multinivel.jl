"""
Ajuste de modelos lineares mistos com MixedModels.jl, chamado pelo worker Julia
(`workers/multinivel_workers.py`) via juliacall.

O Python entrega só números: y (já transformado), a matriz dos efeitos fixos sem a
constante, o código inteiro do grupo de cada linha e os índices (base 1) das colunas de X
que ganham inclinação aleatória. A fórmula é montada com `term()`, sem texto interpretado:

    y ~ 1 + x1 + … + xp + (1 + xa + … | grupo)

Nada fica em variáveis globais: `ajustar` devolve um NamedTuple com arrays e escalares, e
o Python calcula o resto (previsões, métricas, ICC, R² de Nakagawa, AME, I de Moran).
"""
module Multinivel

using LinearAlgebra: BLAS
using MixedModels
using StatsModels: term

export ajustar, configurar, versoes

"""Uma thread de BLAS no worker, como nos workers Python (o paralelismo é do pool)."""
configurar() = BLAS.set_num_threads(1)

"""Versões do Julia e do MixedModels.jl, para os metadados da resposta."""
versoes() = Dict("julia" => string(VERSION), "mixedmodels" => string(pkgversion(MixedModels)))

nome_coluna(j::Integer) = Symbol("x", j)

"""
    ajustar(y, X, grupo, aleatorias, reml)

Ajusta `y ~ 1 + X + (1 + X[:, aleatorias] | grupo)` por REML (`reml = true`) ou máxima
verossimilhança. Devolve, na ordem dos níveis de `grupo` (crescente):

- `coeficientes`, `erros_padrao`, `vcov`: efeitos fixos (intercepto primeiro);
- `sigma2`: variância residual; `cov_aleatoria`: Σ dos efeitos aleatórios (k × k,
  intercepto primeiro), igual a σ²ΛΛ';
- `niveis`, `blups` (k × G), `var_condicional` (k × k × G): BLUPs e variâncias
  condicionais de cada grupo;
- `ajustado`: ŷ condicional (com os BLUPs), na ordem das linhas;
- `objetivo`: −2 × log-verossimilhança (restrita, se REML);
- `singular`, `convergencia`, `n_avaliacoes`: estado do otimizador.
"""
function ajustar(
    y::AbstractVector{<:Real},
    X::AbstractMatrix{<:Real},
    grupo::AbstractVector{<:Integer},
    aleatorias::AbstractVector{<:Integer},
    reml::Bool,
)
    p = size(X, 2)
    colunas = [nome_coluna(j) => Vector{Float64}(X[:, j]) for j in 1:p]
    tabela = (; :y => Vector{Float64}(y), colunas..., :grupo => Vector{Int}(grupo))

    fixos = foldl(+, (term(nome_coluna(j)) for j in 1:p); init = term(1))
    no_grupo = foldl(
        +, (term(nome_coluna(j)) for j in aleatorias); init = term(1)
    )
    formula = term(:y) ~ fixos + (no_grupo | term(:grupo))

    modelo = fit(
        MixedModel,
        formula,
        tabela;
        REML = reml,
        progress = false,
        contrasts = Dict(:grupo => Grouping()),
    )

    reterm = only(modelo.reterms)
    lambda = Matrix(only(modelo.λ))
    return (
        nomes_coeficientes = coefnames(modelo),
        coeficientes = coef(modelo),
        erros_padrao = stderror(modelo),
        vcov = Matrix(vcov(modelo)),
        sigma2 = varest(modelo),
        cov_aleatoria = varest(modelo) .* (lambda * lambda'),
        niveis = Vector{Int}(reterm.levels),
        blups = Matrix(only(ranef(modelo))),
        var_condicional = Array(only(condVar(modelo))),
        ajustado = fitted(modelo),
        objetivo = objective(modelo),
        singular = issingular(modelo),
        convergencia = string(modelo.optsum.returnvalue),
        n_avaliacoes = modelo.optsum.feval,
    )
end

end # module
