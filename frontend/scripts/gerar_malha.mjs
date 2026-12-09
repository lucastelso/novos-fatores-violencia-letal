// Gera a malha municipal simplificada do mapa do painel (roadmap 5.6).
//
// Uso, em frontend/:  npm run malha
// Entrada: a malha municipal 2024 do IBGE (BR_Municipios_2024, SIRGAS 2000), em
// ../dados_geo/BR_Municipios_2024/ (fora do git: o .shp tem 287 MB). Saída versionada:
// src/modules/painel/dados/municipios_2024.topo.json (TopoJSON, ~1,9 MB; o Vite a publica em
// /app/assets/ com hash no nome, servida com cache imutável e gzip).
//
// Por que o mapshaper: a simplificação é topológica (cada fronteira entre dois municípios é
// um arco único, simplificado uma vez), então não abre frestas nem sobreposições entre
// vizinhos; e o TopoJSON guarda cada fronteira uma só vez (2,5× menor que o GeoJSON com gzip).
//
// Escolhas: Visvalingam ponderado mantendo 1% dos 17,9 milhões de vértices (keep-shapes: nenhum
// município some); quantização de 1e5 (~5 m na escala do Brasil). Saem as Áreas Operacionais
// "Lagoa dos Patos" e "Lagoa Mirim" (corpos d'água, 4300002 e 4300001). Boa Esperança do Norte
// (MT, 5101837), posterior à lista de 5.570 municípios do banco, fica, sem dado.
import { createHash } from 'node:crypto';
import { createReadStream, readFileSync, statSync } from 'node:fs';
import mapshaper from 'mapshaper';

const ENTRADA = '../dados_geo/BR_Municipios_2024/BR_Municipios_2024.shp';
const SHA256_ENTRADA = '679c58184f7dd37597be9da8af622c22c845e30fbfb05ce316d8b73529b8cfe4';
const SAIDA = 'src/modules/painel/dados/municipios_2024.topo.json';
const AREAS_OPERACIONAIS = ['4300001', '4300002'];
const FEICOES_ESPERADAS = 5571; // 5.573 da malha − 2 áreas operacionais

const sha256 = caminho =>
  new Promise((ok, erro) => {
    const hash = createHash('sha256');
    createReadStream(caminho).on('data', d => hash.update(d)).on('end', () => ok(hash.digest('hex'))).on('error', erro);
  });

const falhar = mensagem => {
  console.error(`ERRO: ${mensagem}`);
  process.exit(1);
};

const hash = await sha256(ENTRADA);
if (hash !== SHA256_ENTRADA) falhar(`a malha de entrada não é a esperada (sha256 ${hash}).`);

await mapshaper.runCommands(
  [
    `-i ${ENTRADA} encoding=utf8`,
    `-filter '${JSON.stringify(AREAS_OPERACIONAIS)}.indexOf(CD_MUN) === -1'`,
    '-filter-fields CD_MUN,NM_MUN,SIGLA_UF',
    '-rename-fields cod_ibge=CD_MUN,nome=NM_MUN,uf=SIGLA_UF',
    '-rename-layers municipios',
    '-simplify weighted 1% keep-shapes',
    `-o ${SAIDA} format=topojson quantization=100000`,
  ].join(' '),
);

// Conferência da saída
const topo = JSON.parse(readFileSync(SAIDA, 'utf8'));
const geometrias = topo.objects?.municipios?.geometries ?? [];
const codigos = geometrias.map(g => g.properties?.cod_ibge);
if (geometrias.length !== FEICOES_ESPERADAS) falhar(`${geometrias.length} feições (esperadas ${FEICOES_ESPERADAS}).`);
if (!codigos.every(c => /^\d{7}$/.test(c))) falhar('há código IBGE fora do formato de 7 dígitos.');
if (new Set(codigos).size !== codigos.length) falhar('há código IBGE repetido.');
if (codigos.some(c => AREAS_OPERACIONAIS.includes(c))) falhar('as áreas operacionais não saíram.');
if (geometrias.some(g => !g.properties?.nome || !/^[A-Z]{2}$/.test(g.properties?.uf ?? ''))) falhar('feição sem nome ou UF.');
console.log(`OK: ${geometrias.length} municípios, ${(statSync(SAIDA).size / 1024).toFixed(0)} kB em ${SAIDA}`);
