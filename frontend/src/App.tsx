import { Route, Routes } from 'react-router-dom';
import { Erro404 } from './shared/components/Erro404';

// Produto público, sem login.
export default function App() {
  return (
    <Routes>
      <Route path="*" element={<Erro404 />} />
    </Routes>
  );
}
