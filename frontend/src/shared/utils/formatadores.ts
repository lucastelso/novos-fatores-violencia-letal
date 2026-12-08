// Formatadores numéricos (pt-BR) das telas de análise.

const formatos = new Map<number, Intl.NumberFormat>();
const formato = (casas: number) => {
  let f = formatos.get(casas);
  if (!f) {
    f = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas });
    formatos.set(casas, f);
  }
  return f;
};

/** Número com `casas` decimais; `-` para nulo ou não finito. */
export const fmt = (valor: number | null | undefined, casas = 3): string =>
  valor === null || valor === undefined || !Number.isFinite(valor) ? '-' : formato(casas).format(valor);

/** Inteiro com separador de milhar. */
export const fmtInteiro = (valor: number | null | undefined): string => fmt(valor, 0);

/** p-valor: 3 casas, ou "< 0,001". */
export const fmtP = (p: number | null | undefined): string => {
  if (p === null || p === undefined || !Number.isFinite(p)) return '-';
  return p < 0.001 ? '< 0,001' : fmt(p, 3);
};

/** Fração como percentual (0,363 → "36,3%"). */
export const fmtPct = (fracao: number | null | undefined, casas = 1): string =>
  fracao === null || fracao === undefined || !Number.isFinite(fracao) ? '-' : `${fmt(fracao * 100, casas)}%`;

// Remove acentos e caixa para comparação em buscas locais
export const normalizarBusca = (str?: string | number | null) => {
  if (str === null || str === undefined) return '';
  return String(str).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
};
