/**
 * Purpose: The sticky control bar for the Prediction screen — a segmented
 *          horizon selector (7 / 30 / 60 / 90 days) and a zone <select>. Pure
 *          presentational: owns no data, only reflects and reports the two
 *          screen-wide criteria (horizonte, zona).
 * Inputs:  horizonte + onHorizonte, zona + onZona, the zona list, disabled.
 * Outputs: A sticky glass bar that wraps on narrow viewports.
 */
import { cn } from '@/lib/cn'

type Horizonte = 7 | 30 | 60 | 90

const HORIZONTES: readonly Horizonte[] = [7, 30, 60, 90]

interface HorizonControlProps {
  horizonte: Horizonte
  onHorizonte: (h: Horizonte) => void
  zona: string | null
  onZona: (z: string) => void
  zonas: string[]
  disabled?: boolean
}

export function HorizonControl({
  horizonte,
  onHorizonte,
  zona,
  onZona,
  zonas,
  disabled = false,
}: HorizonControlProps) {
  return (
    <div className="glass reg sticky top-0 z-10 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-[10px] px-3 py-2">
      <div
        role="group"
        aria-label="Horizonte de proyección"
        className="flex items-center gap-1 rounded-[7px] border border-hair-2 bg-panel-2 p-0.5"
      >
        {HORIZONTES.map((h) => {
          const active = h === horizonte
          return (
            <button
              key={h}
              type="button"
              aria-pressed={active}
              onClick={() => onHorizonte(h)}
              className={cn(
                'mono rounded-[5px] px-2.5 py-1 text-[12px] font-semibold',
                'transition-[transform,background-color,color] duration-150 ease-[var(--ease)] hover:scale-[1.01]',
                'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent',
                active ? 'bg-accent text-white shadow-sm' : 'text-ink-3 hover:text-ink',
              )}
            >
              {h} d
            </button>
          )
        })}
      </div>

      <label className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
        Zona
        <select
          value={zona ?? ''}
          disabled={disabled}
          onChange={(e) => onZona(e.target.value)}
          className={cn(
            'mono rounded-[7px] border border-hair-2 bg-panel-2 px-2 py-1 text-[12px] font-semibold text-ink',
            'transition-colors duration-150 ease-[var(--ease)]',
            'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent',
            'disabled:cursor-not-allowed disabled:opacity-50',
          )}
        >
          {zona == null && (
            <option value="" disabled>
              —
            </option>
          )}
          {zonas.map((z) => (
            <option key={z} value={z}>
              {z}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
