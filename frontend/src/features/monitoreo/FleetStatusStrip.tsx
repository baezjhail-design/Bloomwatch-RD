/**
 * Purpose: The screen's entry point — one compact chip per ESP32 field device
 *          ("Sistema de riego {zona}"), enough to read the whole fleet's health
 *          at a glance (online/offline, battery) before drilling into any one
 *          device. Selecting a chip drives everything below it.
 * Inputs:  FlotaDispositivos query result, the selected device id.
 * Outputs: A glass panel with a horizontally scrollable row of device chips.
 */
import { motion } from 'framer-motion'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { cn } from '@/lib/cn'
import { num } from '@/lib/format'
import type { DispositivoEstado } from '@/lib/types'

const BATERIA_CLASS: Record<DispositivoEstado['estado_bateria'], string> = {
  ok: 'text-ok',
  baja: 'text-warn',
  critica: 'text-crit',
}

interface FleetStatusStripProps {
  dispositivos: DispositivoEstado[]
  isLoading: boolean
  error: unknown
  selected: string | null
  onSelect: (deviceId: string) => void
}

const container = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.04 } },
}

const item = {
  hidden: { opacity: 0, x: -8 },
  visible: { opacity: 1, x: 0, transition: { duration: 0.26, ease: [0.22, 0.61, 0.36, 1] as const } },
}

export function FleetStatusStrip({
  dispositivos,
  isLoading,
  error,
  selected,
  onSelect,
}: FleetStatusStripProps) {
  const enLinea = dispositivos.filter((d) => d.en_linea).length

  return (
    <Panel
      title="Flota ESP32"
      action={
        <span className="mono text-[11px] text-ink-3">
          {enLinea}/{dispositivos.length} en línea
        </span>
      }
    >
      <QueryState isLoading={isLoading} error={error} isEmpty={dispositivos.length === 0}>
        <motion.ul
          variants={container}
          initial="hidden"
          animate="visible"
          className="flex gap-2 overflow-x-auto pb-1"
        >
          {dispositivos.map((d) => {
            const isSelected = d.device_id === selected
            return (
              <motion.li key={d.device_id} variants={item} className="shrink-0">
                <button
                  type="button"
                  onClick={() => onSelect(d.device_id)}
                  aria-pressed={isSelected}
                  title={`Sistema de riego ${d.zona_codigo} · ${d.device_id}`}
                  className={cn(
                    'flex items-center gap-2.5 rounded-[8px] border px-3 py-2 text-left transition-[transform,background-color,border-color] duration-150 ease-[var(--ease)] hover:scale-[1.02]',
                    isSelected
                      ? 'border-accent bg-accent-soft'
                      : 'border-hair bg-panel-2 hover:border-hair-2',
                  )}
                >
                  <span
                    aria-hidden
                    className={cn(
                      'h-1.5 w-1.5 shrink-0 rounded-full',
                      d.en_linea ? 'bg-ok' : 'bg-crit',
                    )}
                  />
                  <div className="flex flex-col">
                    <span className="mono text-[12px] font-bold leading-tight text-ink">
                      Riego {d.zona_codigo}
                    </span>
                    <span className="mono text-[10px] leading-tight text-ink-3">
                      {d.device_id}
                    </span>
                  </div>
                  <span
                    className={cn(
                      'mono ml-1 text-[11px] font-bold',
                      BATERIA_CLASS[d.estado_bateria],
                    )}
                  >
                    {num(d.bateria_pct, 0)}%
                  </span>
                </button>
              </motion.li>
            )
          })}
        </motion.ul>
      </QueryState>
    </Panel>
  )
}
