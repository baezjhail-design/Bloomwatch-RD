/**
 * Purpose: Schematic 6×4 view of the predio — one cell per zone, laid out by
 *          its (fila, columna), filled by state, showing the code, a shape
 *          glyph and soil moisture. This is the default view: instant, legible
 *          on a projector, and it never depends on map tiles loading.
 * Inputs:  ScadaGrid zones; the selected code; an onSelect callback.
 * Outputs: A responsive grid of buttons.
 */
import { cn } from '@/lib/cn'
import { ESTADO_META } from '@/lib/estado'
import { num } from '@/lib/format'
import type { ScadaZona } from '@/lib/types'

interface ZoneSchematicProps {
  zonas: ScadaZona[]
  selected: string | null
  onSelect: (codigo: string) => void
}

export function ZoneSchematic({ zonas, selected, onSelect }: ZoneSchematicProps) {
  const columns = Math.max(1, ...zonas.map((z) => z.columna + 1))
  const ordered = [...zonas].sort((a, b) => a.fila - b.fila || a.columna - b.columna)

  return (
    <div
      className="grid gap-2"
      style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}
    >
      {ordered.map((z) => {
        const meta = ESTADO_META[z.estado.estado]
        const isSelected = z.codigo === selected
        return (
          <button
            key={z.codigo}
            type="button"
            onClick={() => onSelect(z.codigo)}
            aria-pressed={isSelected}
            className={cn(
              'flex aspect-[5/4] flex-col justify-between rounded-[7px] border p-2 text-left transition-transform',
              'hover:-translate-y-0.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent',
              isSelected && 'ring-2 ring-accent ring-offset-1 ring-offset-transparent',
            )}
            style={{ background: meta.tint, borderColor: meta.line }}
          >
            <span className="flex items-center justify-between">
              <span className="mono text-[12px] font-bold" style={{ color: meta.color }}>
                {z.codigo}
              </span>
              <span className="text-[11px]" style={{ color: meta.color }} aria-hidden>
                {meta.glyph}
              </span>
            </span>
            <span className="mono text-[11px] text-ink-2">
              {z.resumen.humedad_suelo_pct == null
                ? 'sin dato'
                : `${num(z.resumen.humedad_suelo_pct)}%`}
            </span>
          </button>
        )
      })}
    </div>
  )
}
