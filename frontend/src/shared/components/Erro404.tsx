import { Link, useLocation } from 'react-router-dom';

// Fallback de rota desconhecida (<Route path="*" />)
export function Erro404() {
  const location = useLocation();

  return (
    <div className="min-h-screen bg-slate-950 text-white p-10 flex flex-col justify-center items-center">
      <div className="max-w-xl w-full bg-slate-900 border border-slate-700 p-8 rounded-2xl shadow-2xl">
        <h1 className="text-2xl font-bold border-b border-slate-700 pb-2 text-slate-100">Página não encontrada</h1>
        <div className="bg-black/40 p-4 mt-6 mb-6 rounded-lg border border-slate-800">
          <p className="text-xs uppercase tracking-wider text-slate-400 mb-1">Endereço:</p>
          <strong className="text-lg text-amber-400 font-mono break-all">{location.pathname}</strong>
        </div>
        <Link to="/" className="inline-block bg-slate-800 hover:bg-slate-700 text-slate-200 px-6 py-3 rounded-lg border border-slate-700 transition-colors">
          Voltar ao painel
        </Link>
      </div>
    </div>
  );
}
