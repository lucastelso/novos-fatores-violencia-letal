import { Route, Routes } from 'react-router-dom';
import { Erro404 } from './shared/components/Erro404';
import PainelPage from './modules/painel/pages/PainelPage';

// Produto público, sem login: uma página com abas (na URL) e o 404.
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<PainelPage />} />
      <Route path="*" element={<Erro404 />} />
    </Routes>
  );
}
