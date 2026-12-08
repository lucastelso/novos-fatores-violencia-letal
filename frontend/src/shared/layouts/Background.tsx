interface BackgroundProps {
  // Classe completa do brilho inferior esquerdo (padrão: roxo)
  classeBrilhoInferior?: 'bg-purple-900/10' | 'bg-yellow-900/10' | 'bg-amber-900/10';
}

export function Background({ classeBrilhoInferior = 'bg-purple-900/10' }: BackgroundProps) {
  return (
    <>
      <div className="absolute top-0 left-0 w-full h-96 bg-gradient-to-b from-slate-900 to-transparent -z-10"></div>
      <div className="absolute top-[-10%] right-[-5%] w-96 h-96 bg-blue-900/10 rounded-full blur-3xl -z-10"></div>
      <div className={`absolute bottom-[-10%] left-[-5%] w-96 h-96 ${classeBrilhoInferior} rounded-full blur-3xl -z-10`}></div>
    </>
  );
}
