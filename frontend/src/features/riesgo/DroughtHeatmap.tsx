/**
 * Purpose: Spatial drought-intensity view of the predio — one cell per zone,
 *          laid out by (fila, columna) like the SCADA schematic, but filled by
 *          a CONTINUOUS colour gradient instead of the three discrete status
 *          tints. Deliberately distinct from the Mapa SCADA's solid-block
 *          language: a glance shows WHERE the predio trends dry, without
 *          reading the risk board row by row.
 * Inputs:  MapaSequiaCelda[]; the selected code; an onSelect callback.
 * Outputs: A responsive grid of buttons, colour-coded by `intensidad` (0..1).
 */
import { motion } from 'framer-motion'

import { cn } from '@/lib/cn'
import { num } from '@/lib/format'
import type { MapaSequiaCelda } from '@/lib/types'

interface DroughtHeatmapProps {
  celdas: MapaSequiaCelda[]
  selected: string | null
  onSelect: (codigo: string) => void
}

// Three-stop continuous ramp over the app's own status hues (ok -> warn ->
// crit), so "how dry" reads as intensity, never as an optimo/atencion/critico
// verdict — that vocabulary stays exclusive to ESTADO_META / the SCADA grid.
const STOPS: readonly [number, number, number][] = [
  [227, 241, 232], // ok-tint  #e3f1e8
  [248, 235, 214], // warn-tint #f8ebd6
  [248, 225, 222], // crit-tint #f8e1de
]
const LINE_STOPS: readonly [number, number, number][] = [
  [28, 122, 67], // ok
  [163, 92, 7], // warn
  [176, 42, 31], // crit
]

function lerp(a: number, b: number, t: number): number {
  return Math.round(a + (b - a) * t)
}

function rampColor(stops: readonly [number, number, number][], t: number): string {
  const clamped = Math.max(0, Math.min(1, t))
  const segment = clamped * (stops.length - 1)
  const i = Math.min(stops.length - 2, Math.floor(segment))
  const localT = segment - i
  const [r1, g1, b1] = stops[i]
  const [r2, g2, b2] = stops[i + 1]
  return `rgb(${lerp(r1, r2, localT)}, ${lerp(g1, g2, localT)}, ${lerp(b1, b2, localT)})`
}

export function DroughtHeatmap({ celdas, selected, onSelect }: DroughtHeatmapProps) {
  const columns = Math.max(1, ...celdas.map((c) => c.columna + 1))
  const ordered = [...celdas].sort((a, b) => a.fila - b.fila || a.columna - b.columna)

  return (
    <div
      className="grid gap-1.5"
      style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}
    >
      {ordered.map((c) => {
        const isSelected = c.zona_codigo === selected
        const bg = rampColor(STOPS, c.intensidad)
        const line = rampColor(LINE_STOPS, c.intensidad)
        return (
          <motion.button
            key={c.zona_codigo}
            type="button"
            onClick={() => onSelect(c.zona_codigo)}
            aria-pressed={isSelected}
            title={`${c.zona_codigo} · intensidad de sequía ${num(c.intensidad * 100)}%`}
            whileHover={{ y: -2 }}
            transition={{ duration: 0.15, ease: [0.22, 0.61, 0.36, 1] }}
            animate={{ backgroundColor: bg, borderColor: line }}
            initial={false}
            className={cn(
              'flex aspect-square flex-col items-center justify-center gap-0.5 rounded-[6px] border text-center',
              'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent',
              isSelected && 'ring-2 ring-accent ring-offset-1 ring-offset-transparent',
            )}
          >
            <span className="mono text-[10.5px] font-bold" style={{ color: line }}>
              {c.zona_codigo}
            </span>
            <span className="mono text-[9px] text-ink-3">{num(c.intensidad * 100)}%</span>
          </motion.button>
        )
      })}
    </div>
  )
}
