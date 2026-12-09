import { useState } from 'react';
import { TriangleAlert } from 'lucide-react';
import { BotaoSecundario } from '../controles/Controles';
import { Modal } from '../ui/Modal';
import { ListaRessalvas } from './Tabelas';

/** Botão "Ressalvas (n)" que abre a lista num modal: lida quando importa, sem ocupar a tela. */
export function BotaoRessalvas({ ressalvas }: { ressalvas: string[] }) {
  const [aberto, setAberto] = useState(false);
  if (!ressalvas.length) return null;
  return (
    <>
      <BotaoSecundario aoClicar={() => setAberto(true)} Icone={TriangleAlert}>Ressalvas ({ressalvas.length})</BotaoSecundario>
      <Modal aberto={aberto} aoFechar={() => setAberto(false)} titulo="Ressalvas de interpretação">
        <ListaRessalvas ressalvas={ressalvas} />
      </Modal>
    </>
  );
}

/** Botão genérico que abre um conteúdo de detalhe num modal. */
export function BotaoDetalhe({ rotulo, titulo, children, largura = 'max-w-4xl' }: { rotulo: string; titulo: string; children: React.ReactNode; largura?: 'max-w-2xl' | 'max-w-4xl' | 'max-w-6xl' }) {
  const [aberto, setAberto] = useState(false);
  return (
    <>
      <BotaoSecundario aoClicar={() => setAberto(true)}>{rotulo}</BotaoSecundario>
      <Modal aberto={aberto} aoFechar={() => setAberto(false)} titulo={titulo} largura={largura}>
        {children}
      </Modal>
    </>
  );
}
