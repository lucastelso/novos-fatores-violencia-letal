import { useParametrosUrl } from '../../../../core/hooks/useParametrosUrl';
import type { ContextoPainel } from '../../contexto';
import { ESQUEMA_MODELOS } from './esquema';
import { ViewComparacaoCV } from './views/ViewComparacaoCV';
import { ViewMultinivel } from './views/ViewMultinivel';
import { ViewOLS } from './views/ViewOLS';
import { ViewRandomForest } from './views/ViewRandomForest';
import { ViewSelecao } from './views/ViewSelecao';

const SUBABAS = [
  { valor: 'ols', rotulo: 'Regressão linear' },
  { valor: 'multinivel', rotulo: 'Multinível' },
  { valor: 'rf', rotulo: 'Random forest' },
  { valor: 'cv', rotulo: 'Comparação (validação cruzada)' },
  { valor: 'selecao', rotulo: 'Seleção de variáveis' },
] as const;

export function AbaModelos({ contexto }: { contexto: ContextoPainel }) {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA_MODELOS);
  return (
    <div className="space-y-6">
      <nav className="flex flex-wrap gap-2" aria-label="Modelos">
        {SUBABAS.map(s => (
          <button
            key={s.valor}
            type="button"
            onClick={() => definirFiltros({ modelo: s.valor }, { historico: 'empilhar' })}
            aria-current={filtros.modelo === s.valor ? 'page' : undefined}
            className={`px-3 py-1.5 rounded-full text-sm border transition-colors cursor-pointer ${
              filtros.modelo === s.valor ? 'bg-amber-500/15 border-amber-500/60 text-amber-200' : 'border-slate-700 text-slate-400 hover:text-slate-200'
            }`}
          >
            {s.rotulo}
          </button>
        ))}
      </nav>
      {contexto.ajuste === null ? (
        <p className="text-sm text-slate-500">Carregando os ajustes da PCA…</p>
      ) : (
        <>
          {filtros.modelo === 'ols' && <ViewOLS contexto={contexto} filtros={filtros} definirFiltros={definirFiltros} />}
          {filtros.modelo === 'multinivel' && <ViewMultinivel contexto={contexto} filtros={filtros} definirFiltros={definirFiltros} />}
          {filtros.modelo === 'rf' && <ViewRandomForest contexto={contexto} filtros={filtros} definirFiltros={definirFiltros} />}
          {filtros.modelo === 'cv' && <ViewComparacaoCV contexto={contexto} filtros={filtros} definirFiltros={definirFiltros} />}
          {filtros.modelo === 'selecao' && <ViewSelecao contexto={contexto} filtros={filtros} definirFiltros={definirFiltros} />}
        </>
      )}
    </div>
  );
}
