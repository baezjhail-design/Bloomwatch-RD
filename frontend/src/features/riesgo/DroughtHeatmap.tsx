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
import { intensityLine, intensityTint } from '@/lib/intensity'
import type { MapaSequiaCelda } from '@/lib/types'

interface DroughtHeatmapProps {
  celdas: MapaSequiaCelda[]
  selected: string | null
  onSelect: (codigo: string) => void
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
        const bg = intensityTint(c.intensidad)
        const line = intensityLine(c.intensidad)
        return (
          <motion.button
            key={c.zona_codigo}
            type="button"
            onClick={() => onSelect(c.zona_codigo)}
            aria-pressed={isSelected}
            title={`${c.zona_codigo} · intensidad de sequía ${num(c.intensidad * 100)}%`}
            whileHover={{ y: -2 }}
            transition={{ duration: 0.15, ease: [0.22, 0.61, 0.36, 1] as const }}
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
