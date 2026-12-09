import type { ReactNode } from 'react';
import { fmt, fmtP } from '../../utils/formatadores';

// Tabelas e blocos de texto dos painéis de resultados estatísticos.

/** Tabela compacta: a 1ª coluna e as de `colunasTexto` à esquerda; as demais (números) à direita, sem quebra. */
export function TabelaSimples({ cabecalho, linhas, rodape, colunasTexto = [] }: { cabecalho: ReactNode[]; linhas: ReactNode[][]; rodape?: ReactNode; colunasTexto?: number[] }) {
  const aEsquerda = (j: number) => j === 0 || colunasTexto.includes(j);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs text-slate-300 tabular-nums">
        <thead>
          <tr className="text-slate-400 border-b border-slate-800">
            {cabecalho.map((c, i) => (
              <th key={i} scope="col" className={`py-1.5 px-2 font-semibold ${aEsquerda(i) ? 'text-left' : 'text-right'}`}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {linhas.map((linha, i) => (
            <tr key={i} className="border-b border-slate-800/60 last:border-0">
              {linha.map((celula, j) => (
                <td key={j} className={`py-1.5 px-2 ${j === 0 ? 'text-left text-slate-200' : aEsquerda(j) ? 'text-left' : 'text-right whitespace-nowrap'}`}>{celula}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rodape && <p className="text-[11px] text-slate-500 mt-2">{rodape}</p>}
    </div>
  );
}

export interface LinhaTeste {
  nome: string;
  hipoteseNula: string;
  estatistica: number | null;
  p: number | null;
}

/** Testes de hipótese com a leitura a 5% (rejeita ou não a hipótese nula). */
export function TabelaTestes({ testes }: { testes: LinhaTeste[] }) {
  return (
    <TabelaSimples
      colunasTexto={[1]}
      cabecalho={['Teste', 'H₀', 'Estatística', 'p', 'H₀ a 5%']}
      linhas={testes.map(t => [
        t.nome,
        // A hipótese é texto: quebra linha (as colunas numéricas, não)
        <span className="text-slate-400 whitespace-normal">{t.hipoteseNula}</span>,
        fmt(t.estatistica, 4),
        fmtP(t.p),
        t.p === null ? '-' : t.p < 0.05 ? <span className="text-amber-300">rejeita</span> : <span className="text-slate-400">não rejeita</span>,
      ])}
    />
  );
}

/** Grade de métricas rotuladas (valor em destaque, rótulo em cinza). */
export function GradeMetricas({ itens }: { itens: { rotulo: string; valor: string; nota?: string }[] }) {
  return (
    <dl className="grid grid-cols-2 sm:grid-cols-3 gap-3">
      {itens.map(item => (
        <div key={item.rotulo} className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2">
          <dt className="text-[10px] uppercase tracking-widest text-slate-400 font-bold">{item.rotulo}</dt>
          <dd className="text-lg font-bold text-white">{item.valor}</dd>
          {item.nota && <dd className="text-[11px] text-slate-500">{item.nota}</dd>}
        </div>
      ))}
    </dl>
  );
}

export function ListaRessalvas({ ressalvas }: { ressalvas: string[] }) {
  return (
    <ul className="list-disc pl-5 space-y-1.5 text-xs text-slate-400 leading-relaxed">
      {ressalvas.map(r => <li key={r}>{r}</li>)}
    </ul>
  );
}

/** Cartão de texto dos painéis laterais. */
export function Bloco({ titulo, children }: { titulo: ReactNode; children: ReactNode }) {
  return (
    <section className="bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-lg min-w-0">
      <h4 className="text-[11px] font-bold uppercase tracking-widest text-slate-300 mb-3">{titulo}</h4>
      {children}
    </section>
  );
}
