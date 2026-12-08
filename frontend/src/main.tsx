import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { isAxiosError } from 'axios';
import { ehTempoEsgotado } from './core/api/client';
import App from './App';
import './index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Repete uma vez só quando faz sentido: sem resposta (rede), backend reiniciando
      // (502/503) ou limite de requisições (429: o nginx aceita 1 cálculo de modelo por
      // segundo). 4xx, 500, 504 e timeout do cliente não melhoram repetindo.
      retry: (failureCount, error) => {
        if (failureCount >= 1 || !isAxiosError(error) || ehTempoEsgotado(error)) return false;
        const status = error.response?.status;
        return status === undefined || status === 429 || status === 502 || status === 503;
      },
      retryDelay: 1500,
      refetchOnWindowFocus: false,
      // Os dados só mudam por ETL: o que já veio vale a sessão inteira
      staleTime: Infinity,
      gcTime: 30 * 60 * 1000,
    },
  },
});

const rootElement = document.getElementById('root');

if (!rootElement) {
  throw new Error('Falha crítica: elemento root não encontrado no index.html');
}

createRoot(rootElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      {/* O basename sincroniza o Router com o Nginx e o Vite (`base` do vite.config.js) */}
      <BrowserRouter basename={import.meta.env.BASE_URL}>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>
);
