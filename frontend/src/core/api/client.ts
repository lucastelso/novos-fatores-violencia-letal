import axios, { isAxiosError } from 'axios';
import { API_BASE_URL } from '../config';

// Um pouco acima do proxy_read_timeout do Nginx (20 s): a resposta 504 do proxy chega
// antes, e o cliente só desiste sozinho se o proxy não responder
export const TIMEOUT_PADRAO_MS = 25_000;

export const ehTempoEsgotado = (erro: unknown): boolean =>
  isAxiosError(erro) && (erro.code === 'ECONNABORTED' || erro.code === 'ETIMEDOUT' || erro.response?.status === 504);

// Mensagem legível de um erro do apiClient: tempo esgotado, limite de requisições, ou o
// `detail` em texto do FastAPI (as mensagens do backend são seguras para a tela)
export const mensagemErroApi = (erro: unknown, padrao: string): string => {
  if (ehTempoEsgotado(erro)) {
    return 'O servidor demorou demais para responder. Tente de novo em instantes.';
  }
  if (isAxiosError(erro)) {
    if (erro.response?.status === 429) {
      return 'Muitos cálculos ao mesmo tempo. Aguarde alguns segundos e tente de novo.';
    }
    const detalhe: unknown = erro.response?.data?.detail;
    if (typeof detalhe === 'string' && detalhe) return detalhe;
  }
  return padrao;
};

// Produto público, sem login: sem cookie de sessão e sem tratamento de 401
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: TIMEOUT_PADRAO_MS,
});
