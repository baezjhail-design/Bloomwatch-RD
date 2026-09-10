/**
 * Purpose: Frontend mirror of the backend MetaOrigen provenance model, plus the
 *          helpers the UI uses to render where a value came from and how old it
 *          is. A synthetic estimate must never be able to look like a real
 *          measurement.
 * Inputs:  the `origen` object attached to measured API responses.
 * Outputs: MetaOrigen type, FuenteOrigen union, ORIGEN_META presentation map,
 *          formatAntiguedad().
 */
import { ago } from './format'

export type FuenteOrigen = 'satelite' | 'sensor' | 'clima' | 'sintetico' | 'externo'

export interface MetaOrigen {
  fuente: FuenteOrigen
  detalle: string
  capturado_en: string | null
  confianza: number | null
}

interface OrigenPresentation {
  /** Short word for the chip. */
  label: string
  /** A glyph that carries meaning without colour (accessibility). */
  glyph: string
  /** Token classes: tint bg + text + border. */
  className: string
}

export const ORIGEN_META: Record<FuenteOrigen, OrigenPresentation> = {
  satelite: {
    label: 'Satélite',
    glyph: '◈',
    className: 'border-accent/40 bg-accent-soft text-accent',
  },
  sensor: {
    label: 'Sensor',
    glyph: '◉',
    className: 'border-ok-line bg-ok-tint text-ok',
  },
  clima: {
    label: 'Clima',
    glyph: '◐',
    className: 'border-accent/40 bg-accent-soft text-accent',
  },
  externo: {
    label: 'Sistema externo',
    glyph: '⇄',
    className: 'border-hair-2 bg-panel-2 text-ink-2',
  },
  sintetico: {
    label: 'Sintético',
    glyph: '◇',
    className: 'border-warn-line bg-warn-tint text-warn',
  },
}

/** "hace 3 d" / "hace 41 min" / "—" when there is no capture instant. */
export function formatAntiguedad(capturadoEn: string | null): string {
  if (!capturadoEn) return '—'
  return ago(capturadoEn)
}
