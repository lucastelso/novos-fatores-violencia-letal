// Malha municipal do mapa: TopoJSON versionado (gerado por scripts/gerar_malha.mjs), publicado
// pelo Vite em /app/assets/ com hash no nome (cache imutável). Convertido para GeoJSON pelo
// topojson-client e registrado no ECharts uma vez por sessão.
import { useQuery } from '@tanstack/react-query';
import * as echarts from 'echarts/core';
import { feature } from 'topojson-client';
import type { GeometryCollection, Topology } from 'topojson-specification';
import urlMalha from '../../modules/painel/dados/municipios_2024.topo.json?url';

export const NOME_MAPA = 'municipios_2024';

export interface PropriedadesMunicipio {
  cod_ibge: string;
  nome: string;
  uf: string;
}

type MalhaTopo = Topology<{ municipios: GeometryCollection<PropriedadesMunicipio> }>;

/** Nome e UF de cada código IBGE da malha (para tooltips e tabelas). */
export type IndiceMunicipios = Map<string, PropriedadesMunicipio>;

async function carregarMalha(signal: AbortSignal): Promise<IndiceMunicipios> {
  const resposta = await fetch(urlMalha, { signal });
  if (!resposta.ok) throw new Error(`Malha indisponível (${resposta.status}).`);
  const topo = (await resposta.json()) as MalhaTopo;
  const geo = feature(topo, topo.objects.municipios);
  echarts.registerMap(NOME_MAPA, geo as unknown as Parameters<typeof echarts.registerMap>[1]);
  return new Map(geo.features.map(f => [f.properties.cod_ibge, f.properties]));
}

export const useMalhaMunicipal = () =>
  useQuery({ queryKey: ['malha', urlMalha], queryFn: ({ signal }) => carregarMalha(signal), staleTime: Infinity, gcTime: Infinity });
