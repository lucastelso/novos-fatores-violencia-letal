import { fmt, fmtP } from '../../utils/formatadores';
import { TabelaSimples } from './Tabelas';

interface EfeitoMarginal {
  ame: number | null;
  erro_padrao: number | null;
  ic_95: (number | null)[];
}

interface Parametros {
  coeficientes: Record<string, number>;
  erros_padrao: Record<string, number>;
  p_valores: Record<string, number>;
  ic_95: Record<string, number[]>;
  efeito_marginal_medio: Record<string, EfeitoMarginal>;
  replicacao_tcc: Record<string, number | null>;
}

/**
 * Coeficientes na escala do ajuste (β, EP, IC 95%, p), o efeito marginal médio na escala da
 * taxa (AME, IC 95%) e a replicação da Tabela 10 do TCC (inversa da transformação aplicada a
 * cada β, só para conferência).
 */
export function TabelaCoeficientes({ parametros, nomeTermo, comTransformacao }: { parametros: Parametros; nomeTermo: (t: string) => string; comTransformacao: boolean }) {
  const termos = Object.keys(parametros.coeficientes);
  return (
    <TabelaSimples
      cabecalho={['Termo', 'β', 'EP', 'IC 95% de β', 'p', 'AME (taxa)', 'IC 95% do AME', ...(comTransformacao ? ['Replicação TCC'] : [])]}
      linhas={termos.map(t => {
        const ame = parametros.efeito_marginal_medio[t];
        const ic = parametros.ic_95[t] ?? [];
        return [
          nomeTermo(t),
          fmt(parametros.coeficientes[t], 3),
          fmt(parametros.erros_padrao[t], 3),
          `[${fmt(ic[0], 3)}; ${fmt(ic[1], 3)}]`,
          fmtP(parametros.p_valores[t]),
          ame ? fmt(ame.ame, 2) : '-',
          ame ? `[${fmt(ame.ic_95[0], 2)}; ${fmt(ame.ic_95[1], 2)}]` : '-',
          ...(comTransformacao ? [fmt(parametros.replicacao_tcc[t], 3)] : []),
        ];
      })}
      rodape={
        comTransformacao
          ? 'β na escala transformada. AME: variação média da taxa (por 100 mil) por unidade do fator. A replicação do TCC aplica a inversa da transformação a cada β isoladamente: no intercepto é o ŷ com os fatores em zero; nas inclinações, não é efeito na escala da taxa (use o AME).'
          : 'Sem transformação, o AME é o próprio β.'
      }
    />
  );
}

/** Nota de rodapé com os detalhes do I de Moran (esperado, z, permutações, vizinhança). */
export function NotaMoran({ k, distanciaMaxima, permutacoes }: { k: number; distanciaMaxima: number; permutacoes: number }) {
  return (
    <p className="text-[11px] text-slate-500 mt-2">
      I de Moran com os {k} vizinhos mais próximos (centroides do IBGE; o mais distante a {fmt(distanciaMaxima, 0)} km); resíduos de OLS pelo teste
      analítico de Cliff e Ord, os demais por {permutacoes} permutações. Autocorrelação nos resíduos torna os erros-padrão otimistas.
    </p>
  );
}

