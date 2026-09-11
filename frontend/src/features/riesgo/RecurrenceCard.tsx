/**
 * Purpose: The "heart" of the Riesgos screen (spec §4.4, Parte C) — one row per
 *          `ReincidenciaZona`, surfacing not just today's state but the PATTERN:
 *          how many times a zone has repeated a problem, whether it is
 *          accelerating or spacing out, and whether it reads as a hardware
 *          fault or an agronomic habit. A self-scaled mini-timeline per row
 *          plots each zone's own occurrence dates so the spacing itself (tight
 *          vs spread) communicates `tendencia` at a glance.
 * Inputs:  `reincidencias` (ReincidenciaZona[]), `isLoading`, `error`, and an
 *          optional `onVerRecomendacion(recomendacionId)` callback.
 * Outputs: A glass panel with a scrollable, per-zone recurrence list.
 */
import { motion, useReducedMotion, type Variants } from 'framer-motion'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { cn } from '@/lib/cn'
import { dateShort } from '@/lib/format'
import type { ReincidenciaZona } from '@/lib/types'

const TIPO_LABEL: Record<ReincidenciaZona['tipo'], string> = {
  sub_riego: 'Sub-riego',
  sobre_riego: 'Sobre-riego',
  estres_termico: 'Estrés térmico',
}

const TENDENCIA: Record<
  ReincidenciaZona['tendencia'],
  { glyph: string; label: string; className: string }
> = {
  acelera: { glyph: '▲', label: 'Acelera', className: 'text-crit' },
  espacia: { glyph: '▼', label: 'Se espacia', className: 'text-ok' },
  estable: { glyph: '→', label: 'Estable', className: 'text-ink-3' },
}

// Hardware leans on --crit tones (a device not responding is the more urgent
// read); agronomico leans on --warn tones (a manageable practice issue).
// Existing tint/line token pairs only — no invented hex.
const CLASIFICACION: Record<ReincidenciaZona['clasificacion'], { label: string; className: string }> = {
  hardware: { label: 'Hardware', className: 'bg-crit-tint text-crit border-crit-line' },
  agronomico: { label: 'Agronómico', className: 'bg-warn-tint text-warn border-warn-line' },
}

interface RecurrenceCardProps {
  reincidencias: ReincidenciaZona[]
  isLoading: boolean
  error: unknown
  onVerRecomendacion?: (recomendacionId: string) => void
}

export function RecurrenceCard({
  reincidencias,
  isLoading,
  error,
  onVerRecomendacion,
}: RecurrenceCardProps) {
  return (
    <Panel title="Reincidencia y patrón">
      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={reincidencias.length === 0}
        emptyLabel="Sin patrones recurrentes en este horizonte."
      >
        <ul className="flex max-h-[420px] flex-col overflow-y-auto">
          {reincidencias.map((zona) => (
            <li key={`${zona.zona_codigo}-${zona.tipo}`}>
              <RecurrenceRow zona={zona} onVerRecomendacion={onVerRecomendacion} />
            </li>
          ))}
        </ul>
      </QueryState>
    </Panel>
  )
}

const timelineVariants: Variants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.07, delayChildren: 0.1 } },
}

const lineVariants: Variants = {
  hidden: { pathLength: 0 },
  visible: { pathLength: 1, transition: { duration: 0.55, ease: [0.22, 0.61, 0.36, 1] as const } },
}

const dotVariants: Variants = {
  hidden: { opacity: 0, scale: 0.3 },
  visible: { opacity: 1, scale: 1, transition: { duration: 0.22, ease: [0.22, 0.61, 0.36, 1] as const } },
}

function RecurrenceRow({
  zona,
  onVerRecomendacion,
}: {
  zona: ReincidenciaZona
  onVerRecomendacion?: (recomendacionId: string) => void
}) {
  const reduce = useReducedMotion()
  const tendencia = TENDENCIA[zona.tendencia]
  const clasificacion = CLASIFICACION[zona.clasificacion]

  const points = [...zona.ocurrencias]
    .map((iso) => ({ iso, ts: new Date(iso).getTime() }))
    .sort((a, b) => a.ts - b.ts)
  const min = points.length ? points[0].ts : 0
  const max = points.length ? points[points.length - 1].ts : 0
  const span = max - min

  const W = 300
  const H = 28
  const PAD = 10
  const y = H / 2
  const x = (i: number) => {
    if (span > 0) return PAD + ((points[i].ts - min) / span) * (W - 2 * PAD)
    // Degenerate range (all occurrences same day, or a single point): spread
    // evenly so markers never overlap into a single unreadable dot.
    return points.length > 1 ? PAD + (i / (points.length - 1)) * (W - 2 * PAD) : W / 2
  }

  return (
    <div
      className={cn(
        'flex flex-col gap-2 border-t border-hair px-1 py-3 first:border-t-0',
        'transition-transform duration-150 ease-[var(--ease)] hover:scale-[1.01]',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5">
        <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
          <span className="mono text-[13px] font-bold text-ink">{zona.zona_codigo}</span>
          <span className="text-[12px] text-ink-2">{TIPO_LABEL[zona.tipo]}</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="mono text-[20px] font-bold leading-none text-ink">×{zona.conteo}</span>
          <span
            className={cn(
              'mono inline-flex items-center gap-1 text-[11px] font-bold',
              tendencia.className,
            )}
          >
            <span aria-hidden>{tendencia.glyph}</span>
            {tendencia.label}
          </span>
          <span
            className={cn(
              'mono inline-flex items-center rounded-[4px] border px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.04em]',
              clasificacion.className,
            )}
          >
            {clasificacion.label}
          </span>
        </div>
      </div>

      <div>
        <motion.svg
          viewBox={`0 0 ${W} ${H}`}
          className="block h-[28px] w-full"
          preserveAspectRatio="none"
          initial={reduce ? 'visible' : 'hidden'}
          whileInView={reduce ? undefined : 'visible'}
          viewport={{ once: true, amount: 0.4 }}
          variants={timelineVariants}
        >
          <motion.line
            x1={PAD}
            y1={y}
            x2={W - PAD}
            y2={y}
            stroke="var(--color-hair-2)"
            strokeWidth={1.5}
            variants={lineVariants}
          />
          {points.map((p, i) => (
            <motion.circle
              key={p.iso}
              cx={x(i)}
              cy={y}
              r={i === points.length - 1 ? 4 : 3}
              fill={i === points.length - 1 ? 'var(--color-accent-strong)' : 'var(--color-accent)'}
              variants={dotVariants}
            >
              <title>{dateShort(p.iso)}</title>
            </motion.circle>
          ))}
        </motion.svg>
        {points.length > 0 && (
          <div className="mono mt-0.5 flex justify-between text-[10px] text-ink-3">
            <span>{dateShort(points[0].iso)}</span>
            {points.length > 1 && <span>{dateShort(points[points.length - 1].iso)}</span>}
          </div>
        )}
      </div>

      {zona.recomendacion_id && (
        <button
          type="button"
          onClick={() => onVerRecomendacion?.(zona.recomendacion_id as string)}
          className="mono w-fit text-left text-[11px] font-semibold text-accent underline-offset-2 transition-colors duration-150 ease-[var(--ease)] hover:text-accent-strong hover:underline"
        >
          esta reincidencia generó 1 recomendación activa →
        </button>
      )}
    </div>
  )
}
