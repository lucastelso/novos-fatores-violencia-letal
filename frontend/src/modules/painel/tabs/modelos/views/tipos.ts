import type { AlteracaoEsquema, ValoresEsquema } from '../../../../../core/hooks/useParametrosUrl';
import type { ContextoPainel } from '../../../contexto';
import type { ESQUEMA_MODELOS } from '../esquema';

export interface PropsView {
  contexto: ContextoPainel;
  filtros: ValoresEsquema<typeof ESQUEMA_MODELOS>;
  definirFiltros: (alteracao: AlteracaoEsquema<typeof ESQUEMA_MODELOS>) => void;
}
