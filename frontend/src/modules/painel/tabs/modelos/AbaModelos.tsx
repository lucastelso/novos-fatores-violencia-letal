import { useParametrosUrl } from '../../../../core/hooks/useParametrosUrl';
import type { ContextoPainel } from '../../contexto';
import { ESQUEMA_MODELOS } from './esquema';
import { ViewComparacaoCV } from './views/ViewComparacaoCV';
import { ViewMultinivel } from './views/ViewMultinivel';
import { ViewOLS } from './views/ViewOLS';
import { ViewRandomForest } from './views/ViewRandomForest';
import { ViewSelecao } from './views/ViewSelecao';

// As sub-telas ficam na navegação lateral (Modelos → …); aqui só a tela escolhida
export function AbaModelos({ contexto }: { contexto: ContextoPainel }) {
  const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA_MODELOS);
  if (contexto.ajuste === null) return <p className="text-sm text-texto-3">Carregando os ajustes da PCA…</p>;
  const props = { contexto, filtros, definirFiltros };
  return (
    <>
      {filtros.modelo === 'ols' && <ViewOLS {...props} />}
      {filtros.modelo === 'multinivel' && <ViewMultinivel {...props} />}
      {filtros.modelo === 'rf' && <ViewRandomForest {...props} />}
      {filtros.modelo === 'cv' && <ViewComparacaoCV {...props} />}
      {filtros.modelo === 'selecao' && <ViewSelecao {...props} />}
    </>
  );
}
