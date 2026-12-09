import type { ReactNode } from 'react';
import type { ChaveAjuda } from '../../ajuda/glossario';
import { fmt, fmtP } from '../../utils/formatadores';
import { Ajuda } from '../ui/Ajuda';

/** Tabela compacta: a 1ª coluna e as de `colunasTexto` à esquerda; as demais (números) à direita, sem quebra. */
export function TabelaSimples({ cabecalho, linhas, rodape, colunasTexto = [] }: { cabecalho: ReactNode[]; linhas: ReactNode[][]; rodape?: ReactNode; colunasTexto?: number[] }) {
  const aEsquerda = (j: number) => j === 0 || colunasTexto.includes(j);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs text-texto-2 tabular-nums">
        <thead>
          <tr className="text-texto-3 border-b border-borda">
            {cabecalho.map((c, i) => (
              <th key={i} scope="col" className={`py-2 px-2 font-medium ${aEsquerda(i) ? 'text-left' : 'text-right'}`}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {linhas.map((linha, i) => (
            <tr key={i} className="border-b border-borda/70 last:border-0 hover:bg-superficie-2">
              {linha.map((celula, j) => (
                <td key={j} className={`py-1.5 px-2 ${j === 0 ? 'text-left text-texto' : aEsquerda(j) ? 'text-left' : 'text-right whitespace-nowrap'}`}>{celula}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rodape && <p className="text-[11px] text-texto-3 mt-2 leading-relaxed">{rodape}</p>}
    </div>
  );
}

export interface LinhaTeste {
  nome: string;
  hipoteseNula: string;
  estatistica: number | null;
  p: number | null;
  ajuda?: ChaveAjuda;
}

/** Testes de hipótese com a leitura a 5% e a ajuda (?) de cada um. */
export function TabelaTestes({ testes }: { testes: LinhaTeste[] }) {
  return (
    <TabelaSimples
      colunasTexto={[1]}
      cabecalho={['Teste', 'H₀', 'Estatística', 'p', 'H₀ a 5%']}
      linhas={testes.map(t => [
        <span className="inline-flex items-center gap-1">{t.nome} {t.ajuda && <Ajuda chave={t.ajuda} />}</span>,
        // A hipótese é texto: quebra linha (as colunas numéricas, não)
        <span className="text-texto-3 whitespace-normal">{t.hipoteseNula}</span>,
        fmt(t.estatistica, 4),
        fmtP(t.p),
        t.p === null ? '-' : t.p < 0.05 ? <span className="font-medium text-alerta">rejeita</span> : <span className="text-texto-3">não rejeita</span>,
      ])}
    />
  );
}

export function ListaRessalvas({ ressalvas }: { ressalvas: string[] }) {
  return (
    <ul className="list-disc pl-5 space-y-2 text-sm text-texto-2 leading-relaxed">
      {ressalvas.map(r => <li key={r}>{r}</li>)}
    </ul>
  );
}

/** Cartão de conteúdo (tabelas, textos). */
export function Bloco({ titulo, acoes, children }: { titulo: ReactNode; acoes?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-borda bg-superficie p-4 shadow-sm min-w-0">
      <header className="flex items-center justify-between gap-3 mb-3">
        <h4 className="text-sm font-semibold text-texto flex items-center gap-1.5">{titulo}</h4>
        {acoes && <div className="flex items-center gap-2">{acoes}</div>}
      </header>
      {children}
    </section>
  );
}
