import { useCallback, useEffect, useEffectEvent, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useDebounce } from './useDebounce';

/**
 * Um parâmetro da query string: chave, padrão, leitura validada e escrita.
 * Crie com as fábricas `param*` abaixo; não monte à mão.
 */
export interface Parametro<T> {
  /** Nome na URL (kebab-case). Trocá-lo quebra os links já salvos. */
  readonly chave: string;
  /** Valor quando a chave está ausente ou inválida. Igual ao padrão, a chave sai da URL. */
  readonly padrao: T;
  /** Recebe `getAll(chave)`; `undefined` = ausente ou inválido (vale o padrão). */
  ler(valores: readonly string[]): T | undefined;
  /** Textos gravados na URL; `[]` = sem a chave. */
  escrever(valor: T): string[];
}

type Esquema = Record<string, Parametro<unknown>>;

/** Valores tipados de um esquema (o que `useParametrosUrl` devolve). */
export type ValoresEsquema<E extends Esquema> = { [K in keyof E]: E[K] extends Parametro<infer T> ? T : never };

/** Alteração parcial: `undefined` não mexe na chave; `null` remove a chave (volta ao padrão). */
export type AlteracaoEsquema<E extends Esquema> = { [K in keyof E]?: ValoresEsquema<E>[K] | null };

/** `substituir` (replace) para filtros; `empilhar` (push) para troca de aba. */
export type ModoHistorico = 'substituir' | 'empilhar';

/** Valor de uma lista branca. O tipo literal é inferido de `valores`. */
export function paramEnum<const V extends readonly string[]>(chave: string, valores: V, padrao: V[number]): Parametro<V[number]> {
  return {
    chave,
    padrao,
    ler: ([texto]) => valores.find(v => v === texto),
    escrever: valor => [valor],
  };
}

/** Inteiro em [min, max], só dígitos (`4.5`, `4abc` e ` 4` são inválidos). `padrao` pode ser `null`. */
export function paramInteiro<P extends number | null>(chave: string, { min, max, padrao }: { min: number; max: number; padrao: P }): Parametro<number | P> {
  return {
    chave,
    padrao,
    ler: ([texto = '']) => {
      if (!/^-?\d+$/.test(texto)) return undefined;
      const valor = Number(texto);
      return valor >= min && valor <= max ? valor : undefined;
    },
    escrever: valor => (valor === null ? [] : [String(valor)]),
  };
}

/** Interruptor: `1` ligado, `0` desligado. */
export function paramBooleano(chave: string, padrao: boolean): Parametro<boolean> {
  return {
    chave,
    padrao,
    ler: ([texto]) => (texto === '1' ? true : texto === '0' ? false : undefined),
    escrever: valor => [valor ? '1' : '0'],
  };
}

/**
 * Data AAAA-MM-DD que existe no calendário (2020-13-40 e 2025-02-30 são inválidas) e não é
 * anterior a `minimo`. Devolve a própria data ou `undefined`.
 */
export function lerDataIso(texto: string, minimo?: string): string | undefined {
  const partes = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texto);
  if (!partes) return undefined;
  const [, ano, mes, dia] = partes.map(Number);
  const data = new Date(Date.UTC(ano, mes - 1, dia));
  const existe = data.getUTCFullYear() === ano && data.getUTCMonth() === mes - 1 && data.getUTCDate() === dia;
  if (!existe || (minimo !== undefined && texto < minimo)) return undefined;
  return texto;
}

/** Data AAAA-MM-DD validada por `lerDataIso`. `padrao` pode ser `null` (ex.: "hoje", resolvido na tela). */
export function paramData<P extends string | null>(chave: string, { minimo, padrao }: { minimo?: string; padrao: P }): Parametro<string | P> {
  return {
    chave,
    padrao,
    ler: ([texto = '']) => lerDataIso(texto, minimo),
    escrever: valor => (valor === null ? [] : [valor]),
  };
}

/**
 * Texto livre curto, de 1 a `maxComprimento` caracteres. Padrão `null`. Por padrão tira os espaços
 * das pontas; `aparar: false` mantém o texto exato (identificador comparado com o valor bruto da API).
 */
export function paramTexto(chave: string, { maxComprimento, aparar = true }: { maxComprimento: number; aparar?: boolean }): Parametro<string | null> {
  return {
    chave,
    padrao: null,
    ler: ([texto = '']) => {
      const lido = aparar ? texto.trim() : texto;
      return lido.trim().length > 0 && lido.length <= maxComprimento ? lido : undefined;
    },
    escrever: valor => (valor === null ? [] : [valor]),
  };
}

/** Situação de um valor da URL validado contra dados já carregados (ver `validarContraCarregados`). */
export type SituacaoValidacao = 'ausente' | 'pendente' | 'valido' | 'ignorado';

/**
 * Valida um valor da URL contra uma lista já carregada na tela (sem requisição só para validar):
 * - `ausente`: sem valor na URL;
 * - `pendente`: a lista ainda não carregou; o valor vale provisoriamente (a URL não é limpa e a tela
 *   não mostra o estado "sem filtro" como se o valor não existisse);
 * - `valido`: o valor existe na lista;
 * - `ignorado`: a lista carregou e o valor não existe nela; a leitura devolve `null` (sem filtro).
 * Quem chama decide o que é "carregado" (ex.: consulta com sucesso, ou consulta terminada, com erro
 * contando como lista vazia). Nunca reescreva a URL para "corrigir" um valor ignorado.
 */
export function validarContraCarregados<T>(valor: T | null, carregado: boolean, existe: (valor: T) => boolean): { valor: T | null; situacao: SituacaoValidacao } {
  if (valor === null) return { valor: null, situacao: 'ausente' };
  if (!carregado) return { valor, situacao: 'pendente' };
  return existe(valor) ? { valor, situacao: 'valido' } : { valor: null, situacao: 'ignorado' };
}

/**
 * Lista de valores de uma lista branca, em chave repetida (`?ano=2024&ano=2025`, sem vírgula).
 * Na leitura, inválidos e repetidos são descartados sem reordenar (a ordem pode ter significado);
 * sem nenhum válido, vale o padrão. Na escrita, a lista vazia remove a chave.
 */
export function paramLista<const V extends readonly string[]>(chave: string, valores: V, padrao: readonly V[number][]): Parametro<readonly V[number][]> {
  return {
    chave,
    padrao,
    ler: textos => {
      const lidos: V[number][] = [];
      for (const texto of textos) {
        const valor = valores.find(v => v === texto);
        if (valor !== undefined && !lidos.includes(valor)) lidos.push(valor);
      }
      return lidos.length > 0 ? lidos : undefined;
    },
    escrever: lista => [...lista],
  };
}

const mesmosTextos = (a: readonly string[], b: readonly string[]) => a.length === b.length && a.every((texto, i) => texto === b[i]);

function lerFiltros<E extends Esquema>(esquema: E, searchParams: URLSearchParams): ValoresEsquema<E> {
  const entradas = Object.entries(esquema).map(([nome, parametro]) => [nome, parametro.ler(searchParams.getAll(parametro.chave)) ?? parametro.padrao]);
  // Cada valor saiu do ler() (validado) ou é o padrão do próprio parâmetro. O TypeScript não liga
  // Object.fromEntries ao tipo mapeado, daí esta asserção (a única do arquivo)
  return Object.fromEntries(entradas) as ValoresEsquema<E>;
}

/**
 * Estado de tela na query string, descrito por um esquema declarativo (constante de módulo,
 * fora do componente):
 *
 * ```ts
 * const ESQUEMA = {
 *   aba: paramEnum('aba', ['resumo', 'detalhe'], 'resumo'),
 *   k: paramInteiro('k', { min: 2, max: 10, padrao: 4 }),
 * };
 * const [filtros, definirFiltros] = useParametrosUrl(ESQUEMA);
 * definirFiltros({ aba: 'detalhe' }, { historico: 'empilhar' });
 * ```
 *
 * - `filtros` tem os tipos inferidos do esquema. Valor ausente ou inválido vale o padrão. O objeto
 *   é memoizado sobre a URL e pode entrar em `queryKey` e em dependências de `useMemo`.
 * - `definirFiltros(alteracao, { historico })` faz UMA chamada a `setSearchParams` com todas as chaves
 *   da alteração, e nenhuma quando nada muda. Valor igual ao padrão, lista vazia ou `null` removem a
 *   chave; chaves que não são do esquema ficam intactas.
 * - Chame `definirFiltros` uma vez por ação, com todas as chaves juntas: chamadas no mesmo tick não
 *   se acumulam (cada uma parte da URL do render, e a última vence).
 * - `historico`: `substituir` (padrão) para filtros; `empilhar` para troca de aba, para que o Voltar
 *   do navegador volte à aba anterior.
 * - `definirFiltros` NÃO é estável: muda a cada mudança da URL.
 * - Não vai para a URL: busca textual livre (pode ter nome ou documento, e a URL vai para o histórico,
 *   para os logs do proxy e para o Referer das chamadas à API) e estados efêmeros (linha
 *   expandida, zoom, tooltip).
 * - Inputs digitáveis (texto, número, data, range) usam `useCampoUrlComAtraso`: o router aplica a
 *   URL dentro de uma transição, e um input controlado direto por ela perde teclas.
 */
export function useParametrosUrl<E extends Esquema>(esquema: E): [ValoresEsquema<E>, (alteracao: AlteracaoEsquema<E>, opcoes?: { historico?: ModoHistorico }) => void] {
  const [searchParams, setSearchParams] = useSearchParams();

  const filtros = useMemo(() => lerFiltros(esquema, searchParams), [esquema, searchParams]);

  const definirFiltros = useCallback((alteracao: AlteracaoEsquema<E>, { historico = 'substituir' }: { historico?: ModoHistorico } = {}) => {
    const valores: Readonly<Record<string, unknown>> = alteracao;
    const proximo = new URLSearchParams(searchParams);
    let mudou = false;

    for (const [nome, parametro] of Object.entries(esquema)) {
      const valor = valores[nome];
      if (valor === undefined) continue;
      const textos = valor === null ? [] : parametro.escrever(valor);
      const alvo = mesmosTextos(textos, parametro.escrever(parametro.padrao)) ? [] : textos;
      if (mesmosTextos(alvo, searchParams.getAll(parametro.chave))) continue;

      proximo.delete(parametro.chave);
      alvo.forEach(texto => proximo.append(parametro.chave, texto));
      mudou = true;
    }

    // Sem mudança não navega: o navigate empilharia uma entrada repetida no histórico
    if (mudou) setSearchParams(proximo, { replace: historico === 'substituir' });
  }, [esquema, searchParams, setSearchParams]);

  return [filtros, definirFiltros];
}

interface Rascunho { texto: string; doUsuario: boolean; }

interface OpcoesCampoUrlComAtraso<T extends string | number> {
  /** Valor atual na URL (ou o valor efetivo derivado dela). */
  valor: T;
  /** Texto digitado → valor a gravar; `undefined` = ainda inválido (não grava). */
  interpretar: (texto: string) => T | undefined;
  /** Grava na URL (normalmente `v => definirFiltros({ chave: v })`). */
  gravar: (valor: T) => void;
  atrasoMs?: number;
}

/**
 * Input digitável ligado a um parâmetro da URL. Mantém um rascunho local, para a digitação
 * responder na hora, e grava na URL `atrasoMs` depois da última tecla (uma consulta por valor
 * estável, não por tecla).
 *
 * Devolve `[texto, definirTexto, aoSair]`: `texto` e `definirTexto` vão no `value`/`onChange`;
 * `aoSair` (para o `onBlur`) devolve ao valor da URL um rascunho que ficou inválido.
 *
 * Mudança externa da URL (voltar/avançar, troca de aba que mexe no mesmo valor) atualiza o
 * rascunho e nunca é sobrescrita: só grava um rascunho digitado pelo usuário, quando o valor com
 * atraso muda, e não quando a URL muda.
 */
export function useCampoUrlComAtraso<T extends string | number>({ valor, interpretar, gravar, atrasoMs = 400 }: OpcoesCampoUrlComAtraso<T>): [string, (texto: string) => void, () => void] {
  const [rascunho, setRascunho] = useState<Rascunho>(() => ({ texto: String(valor), doUsuario: false }));

  // A URL mudou: o rascunho passa a mostrar o valor dela, a menos que já corresponda a ele
  // (a nossa própria gravação, ao voltar, não apaga o que está sendo digitado, como "" ou "015")
  const [valorAnterior, setValorAnterior] = useState(valor);
  if (valor !== valorAnterior) {
    setValorAnterior(valor);
    if (interpretar(rascunho.texto) !== valor) setRascunho({ texto: String(valor), doUsuario: false });
  }

  // O efeito roda quando o rascunho com atraso muda, nunca quando a URL muda; o efeito-evento lê
  // o valor e o gravar mais recentes sem entrar nas dependências (definirFiltros muda a cada URL)
  const rascunhoAtrasado = useDebounce(rascunho, atrasoMs);
  const aoEstabilizar = useEffectEvent((estavel: Rascunho) => {
    if (!estavel.doUsuario) return;
    const novo = interpretar(estavel.texto);
    if (novo !== undefined && novo !== valor) gravar(novo);
  });
  useEffect(() => {
    aoEstabilizar(rascunhoAtrasado);
  }, [rascunhoAtrasado]);

  const definirTexto = (texto: string) => setRascunho({ texto, doUsuario: true });
  const aoSair = () => {
    if (interpretar(rascunho.texto) === undefined) setRascunho({ texto: String(valor), doUsuario: false });
  };

  return [rascunho.texto, definirTexto, aoSair];
}
