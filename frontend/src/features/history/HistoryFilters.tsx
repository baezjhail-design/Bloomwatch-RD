/**
 * Purpose: Filter controls for the History screen — a date range and a zone
 *          selector. Zones collapse into a summary row so 24 codes don't crowd
 *          the screen; "Todas" clears the filter.
 * Inputs:  current desde/hasta strings, selected codes, all available codes,
 *          and setters.
 * Outputs: A glass panel with the controls.
 */
import { useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'

interface HistoryFiltersProps {
  desde: string
  hasta: string
  onDesde: (v: string) => void
  onHasta: (v: string) => void
  allCodes: string[]
  selected: string[]
  onSelected: (codes: string[]) => void
}

export function HistoryFilters({
  desde,
  hasta,
  onDesde,
  onHasta,
  allCodes,
  selected,
  onSelected,
}: HistoryFiltersProps) {
  const [zonesOpen, setZonesOpen] = useState(false)

  function toggle(code: string) {
    onSelected(
      selected.includes(code) ? selected.filter((c) => c !== code) : [...selected, code],
    )
  }

  return (
    <Panel index="00" title="Rango y zonas">
      <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
        <Field label="Desde">
          <input
            type="date"
            value={desde}
            max={hasta || undefined}
            onChange={(e) => onDesde(e.target.value)}
            className="mono rounded-[6px] border border-hair-2 bg-panel-solid px-2 py-1 text-[12px] text-ink"
          />
        </Field>
        <Field label="Hasta">
          <input
            type="date"
            value={hasta}
            min={desde || undefined}
            onChange={(e) => onHasta(e.target.value)}
            className="mono rounded-[6px] border border-hair-2 bg-panel-solid px-2 py-1 text-[12px] text-ink"
          />
        </Field>

        <div className="min-w-0">
          <span className="block text-[10.5px] uppercase tracking-[0.1em] text-ink-3">Zonas</span>
          <button
            type="button"
            onClick={() => setZonesOpen((v) => !v)}
            className="mono mt-1 rounded-[6px] border border-hair-2 bg-panel-solid px-2.5 py-1 text-[12px] text-ink-2 hover:text-ink"
          >
            {selected.length === 0
              ? 'Todas las zonas'
              : `${selected.length} zona${selected.length === 1 ? '' : 's'}`}{' '}
            <span className="text-ink-3">{zonesOpen ? '▲' : '▼'}</span>
          </button>
        </div>

        {selected.length > 0 && (
          <button
            type="button"
            onClick={() => onSelected([])}
            className="text-[11.5px] font-semibold text-accent"
          >
            Limpiar
          </button>
        )}
      </div>

      {zonesOpen && (
        <div className="mt-3 flex flex-wrap gap-1.5 border-t border-hair pt-3">
          {allCodes.map((code) => (
            <button
              key={code}
              type="button"
              onClick={() => toggle(code)}
              aria-pressed={selected.includes(code)}
              className={cn(
                'mono rounded-[5px] border px-2 py-1 text-[11px] font-semibold transition-colors',
                selected.includes(code)
                  ? 'border-accent bg-accent text-white'
                  : 'border-hair-2 bg-panel-2 text-ink-3 hover:text-ink',
              )}
            >
              {code}
            </button>
          ))}
        </div>
      )}
    </Panel>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="flex flex-col gap-1">
      <span className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</span>
      {children}
    </label>
  )
}
