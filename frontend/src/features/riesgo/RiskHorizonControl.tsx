/**
 * Purpose: The sticky control bar for the Riesgos screen — a segmented horizon
 *          selector (24 h / 7 d / 30 d). Pure presentational: owns no data,
 *          only reflects and reports the one screen-wide criterion. No zone
 *          selector here — unlike Prediction, this screen's "zone" is set by
 *          clicking a row in the risk board, not a fixed control.
 * Inputs:  horizonte + onHorizonte, disabled.
 * Outputs: A sticky glass bar.
 */
import { cn } from '@/lib/cn'
import type { Horizonte } from '@/lib/types'

const HORIZONTES: readonly { value: Horizonte; label: string }[] = [
  { value: '24h', label: '24 h' },
  { value: '7d', label: '7 d' },
  { value: '30d', label: '30 d' },
]

interface RiskHorizonControlProps {
  horizonte: Horizonte
  onHorizonte: (h: Horizonte) => void
  disabled?: boolean
}

export function RiskHorizonControl({
  horizonte,
  onHorizonte,
  disabled = false,
}: RiskHorizonControlProps) {
  return (
    <div className="glass reg sticky top-0 z-10 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-[10px] px-3 py-2">
      <div
        role="group"
        aria-label="Horizonte de riesgo"
        aria-disabled={disabled}
        className="flex items-center gap-1 rounded-[7px] border border-hair-2 bg-panel-2 p-0.5"
      >
        {HORIZONTES.map(({ value, label }) => {
          const active = value === horizonte
          return (
            <button
              key={value}
              type="button"
              disabled={disabled}
              aria-pressed={active}
              onClick={() => onHorizonte(value)}
              className={cn(
                'mono rounded-[5px] px-2.5 py-1 text-[12px] font-semibold',
                'transition-[transform,background-color,color] duration-150 ease-[var(--ease)] hover:scale-[1.01]',
                'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent',
                'disabled:cursor-not-allowed disabled:opacity-50',
                active ? 'bg-accent text-white shadow-sm' : 'text-ink-3 hover:text-ink',
              )}
            >
              {label}
            </button>
          )
        })}
      </div>
      <span className="text-[11px] text-ink-3">
        Recalcula el tablero, el mapa de sequía y la reincidencia.
      </span>
    </div>
  )
}
