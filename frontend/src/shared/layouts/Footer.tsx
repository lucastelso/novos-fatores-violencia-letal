// Rodapé fixo ao fim da página (precisa de um pai `flex flex-col min-h-screen`, por causa do mt-auto)
export function Footer() {
  return (
    <footer className="mt-auto border-t border-slate-800/80 bg-slate-950/80 backdrop-blur-md py-6 px-6 text-center z-10">
      <p className="text-slate-500 text-[11px] font-bold tracking-widest uppercase leading-relaxed">
        Novos fatores da violência letal urbana · replicação e extensão do TCC de Data Science &amp; Analytics (USP/ESALQ, 2025)
      </p>
      <p className="text-slate-500 text-[11px] mt-1">
        Dados: IBGE (Censo 2010 e malha municipal), IPEA (Atlas da Violência), DATASUS. Resultados de associação entre municípios; não autorizam leitura causal nem inferência sobre indivíduos.
      </p>
    </footer>
  );
}
