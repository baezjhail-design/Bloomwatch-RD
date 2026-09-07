/**
 * Purpose: One place for the zone-state vocabulary the whole app shares —
 *          label, distinct shape glyph, and the exact colours used in charts,
 *          map fills and chips. Status is always colour + shape + word.
 * Inputs:  n/a.
 * Outputs: ESTADO_META map, ESTADO_ORDER, and score→estado helper.
 */
import type { Estado } from './types'

export interface EstadoMeta {
  label: string
  glyph: string
  /** Solid colour (chips text, map stroke). */
  color: string
  /** Tint (chip / cell background, chart fill). */
  tint: string
  /** Line colour (chip / cell border). */
  line: string
}

export const ESTADO_META: Record<Estado, EstadoMeta> = {
  optimo: { label: 'Óptimo', glyph: '●', color: '#1c7a43', tint: '#e3f1e8', line: '#b6ddc6' },
  atencion: { label: 'Atención', glyph: '▲', color: '#a35c07', tint: '#f8ebd6', line: '#e7c99e' },
  critico: { label: 'Crítico', glyph: '■', color: '#b02a1f', tint: '#f8e1de', line: '#ecb3ac' },
}

export const ESTADO_ORDER: Estado[] = ['optimo', 'atencion', 'critico']

export function estadoFromScore(score: number): Estado {
  if (score >= 70) return 'optimo'
  if (score >= 45) return 'atencion'
  return 'critico'
}
