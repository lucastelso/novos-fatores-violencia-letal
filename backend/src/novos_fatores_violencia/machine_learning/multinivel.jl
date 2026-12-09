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
    ajustar(y, X, grupo, aleatorias, reml, superior)

Ajusta `y ~ 1 + X + (1 + X[:, aleatorias] | grupo)` por REML (`reml = true`) ou máxima
verossimilhança. Com `superior` não vazio (o código do grupo de nível 3 de cada linha, ex.:
a região), acrescenta um intercepto aleatório por grupo superior, `+ (1 | superior)`: como os
códigos de `grupo` são únicos entre os grupos superiores, o termo equivale ao aninhado.

Devolve:
- `coeficientes`, `erros_padrao`, `vcov`: efeitos fixos (intercepto primeiro);
- `sigma2`: variância residual;
- `termos`: um NamedTuple por termo aleatório, com `nome` ("grupo" ou "superior"),
  `cov` (Σ = σ²ΛΛ', k × k, intercepto primeiro), `niveis` (crescentes), `blups` (k × G) e
  `var_condicional` (k × k × G);
- `ajustado`: ŷ condicional (com todos os BLUPs), na ordem das linhas;
- `objetivo`: −2 × log-verossimilhança (restrita, se REML);
- `singular`, `convergencia`, `n_avaliacoes`: estado do otimizador.
"""
function ajustar(
    y::AbstractVector{<:Real},
    X::AbstractMatrix{<:Real},
    grupo::AbstractVector{<:Integer},
    aleatorias::AbstractVector{<:Integer},
    reml::Bool,
    superior::AbstractVector{<:Integer} = Int[],
)
    p = size(X, 2)
    tres_niveis = !isempty(superior)
    colunas = [nome_coluna(j) => Vector{Float64}(X[:, j]) for j in 1:p]
    tabela = (; :y => Vector{Float64}(y), colunas..., :grupo => Vector{Int}(grupo),
        :superior => tres_niveis ? Vector{Int}(superior) : zeros(Int, length(y)))

    fixos = foldl(+, (term(nome_coluna(j)) for j in 1:p); init = term(1))
    no_grupo = foldl(
        +, (term(nome_coluna(j)) for j in aleatorias); init = term(1)
    )
    aleatorio = (no_grupo | term(:grupo))
    formula = tres_niveis ?
        term(:y) ~ fixos + aleatorio + (term(1) | term(:superior)) :
        term(:y) ~ fixos + aleatorio

    modelo = fit(
        MixedModel,
        formula,
        tabela;
        REML = reml,
        progress = false,
        contrasts = Dict(:grupo => Grouping(), :superior => Grouping()),
    )

    # A ordem dos termos no MixedModels não é a da fórmula: identifica-se pelo nome do grupo
    efeitos = ranef(modelo)
    variancias = condVar(modelo)
    termos = [
        (
            nome = string(fnames(modelo)[i]),
            cov = varest(modelo) .* (Matrix(modelo.λ[i]) * Matrix(modelo.λ[i])'),
            niveis = Vector{Int}(modelo.reterms[i].levels),
            blups = Matrix(efeitos[i]),
            var_condicional = Array(variancias[i]),
        )
        for i in eachindex(modelo.reterms)
    ]
    return (
        nomes_coeficientes = coefnames(modelo),
        coeficientes = coef(modelo),
        erros_padrao = stderror(modelo),
        vcov = Matrix(vcov(modelo)),
        sigma2 = varest(modelo),
        termos = termos,
        ajustado = fitted(modelo),
        objetivo = objective(modelo),
        singular = issingular(modelo),
        convergencia = string(modelo.optsum.returnvalue),
        n_avaliacoes = modelo.optsum.feval,
    )
end

end # module
