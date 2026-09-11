/**
 * Purpose: The screen's hero — a day-by-day projection of the zone's health
 *          score to the chosen horizon, with a band that widens as certainty
 *          falls, the "con recomendación" vs "sin intervención" curves, the area
 *          between them shaded, and the projected difference as the one loud
 *          readout. Phenological milestones are marked on the timeline.
 * Inputs:  the zone code and the horizon in days.
 * Outputs: A wide glass panel with a Chart.js line + the difference stat.
 */
import '@/lib/chartSetup'

import type { Plugin } from 'chart.js'
import { Line } from 'react-chartjs-2'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { num, signed } from '@/lib/format'
import type { HitoProyeccion } from '@/lib/types'

import { progressiveLineAnimation } from './chartMotion'
import { useCountUp } from '@/hooks/useCountUp'
import { useProyeccionZona } from '@/hooks/usePrediccion'

const HITO_LABEL: Record<string, string> = {
  trasplante: 'Trasplante',
  floracion: 'Floración',
  maduracion: 'Maduración',
  cosecha: 'Cosecha',
}

/** Dashed verticals + labels for the milestones that fall inside the window. */
const milestonePlugin: Plugin<'line'> = {
  id: 'hitos',
  afterDatasetsDraw(chart, _args, opts) {
    const hitos = (opts as { hitos?: HitoProyeccion[] }).hitos ?? []
    const x = chart.scales.x
    const { ctx, chartArea } = chart
    ctx.save()
    for (const h of hitos) {
      const px = x.getPixelForValue(h.dia - 1)
      if (px < chartArea.left - 1 || px > chartArea.right + 1) continue
      ctx.beginPath()
      ctx.setLineDash([3, 3])
      ctx.moveTo(px, chartArea.top + 10)
      ctx.lineTo(px, chartArea.bottom)
      ctx.strokeStyle = 'rgba(47, 93, 134, 0.45)'
      ctx.lineWidth = 1
      ctx.stroke()
      ctx.setLineDash([])
      ctx.fillStyle = '#5c6b76'
      ctx.font = "10px 'Fira Code', ui-monospace, monospace"
      ctx.textAlign = px > chartArea.right - 40 ? 'right' : 'left'
      ctx.fillText(HITO_LABEL[h.nombre] ?? h.nombre, px + 3, chartArea.top + 6)
    }
    ctx.restore()
  },
}

interface ProjectionHeroCardProps {
  codigo: string
  horizonteDias: number
}

export function ProjectionHeroCard({ codigo, horizonteDias }: ProjectionHeroCardProps) {
  const q = useProyeccionZona(codigo, horizonteDias)
  const data = q.data
  const diff = data?.diferencia_proyectada ?? 0
  const animatedDiff = useCountUp(diff, { decimals: 1 })

  const puntos = data?.sin_intervencion ?? []
  const labels = puntos.map((p) => p.dia)

  // Two-tier band: a solid inner "most likely" ribbon (half the interval) plus a
  // faint outer band for the full model range, so the con/sin gap stays legible.
  const innerMax = puntos.map((p) => p.valor + (p.maximo - p.valor) * 0.5)
  const innerMin = puntos.map((p) => p.valor - (p.valor - p.minimo) * 0.5)

  const chartData = {
    labels,
    datasets: [
      {
        label: 'Rango alto',
        data: puntos.map((p) => p.maximo),
        borderColor: 'transparent',
        pointRadius: 0,
        fill: '+1',
        backgroundColor: 'rgba(47, 93, 134, 0.07)',
      },
      { label: 'Rango bajo', data: puntos.map((p) => p.minimo), borderColor: 'transparent', pointRadius: 0, fill: false },
      {
        label: 'Banda probable alta',
        data: innerMax,
        borderColor: 'transparent',
        pointRadius: 0,
        fill: '+1',
        backgroundColor: 'rgba(47, 93, 134, 0.15)',
      },
      { label: 'Banda probable baja', data: innerMin, borderColor: 'transparent', pointRadius: 0, fill: false },
      {
        label: 'Sin intervención',
        data: puntos.map((p) => p.valor),
        borderColor: '#46545f',
        borderWidth: 2,
        borderDash: [4, 3],
        pointRadius: 0,
        tension: 0.25,
      },
      {
        label: 'Con recomendación aplicada',
        data: (data?.con_recomendacion ?? []).map((p) => p.valor),
        borderColor: '#2f5d86',
        borderWidth: 3,
        pointRadius: 0,
        tension: 0.25,
        fill: 4, // shade the gap to "sin intervención" — that gap is the argument
        backgroundColor: 'rgba(47, 93, 134, 0.22)',
      },
    ],
  }

  const options = {
    ...baseOptions({
      animations: progressiveLineAnimation(),
      scales: {
        x: baseScale({
          grid: { display: false },
          ticks: {
            autoSkip: true,
            maxRotation: 0,
            maxTicksLimit: 6,
            callback(_v: unknown, i: number) {
              const d = labels[i]
              return d != null ? `+${d} d` : ''
            },
          },
        }),
        y: baseScale({ min: 0, max: 100, ticks: { stepSize: 25 } }),
      },
    }),
    plugins: {
      legend: { display: false },
      tooltip: {
        animation: { duration: 160 },
        filter: (ctx: { datasetIndex: number }) => ctx.datasetIndex >= 4,
        callbacks: {
          title: (items: { label: string }[]) => `Día +${items[0]?.label ?? ''}`,
          label: (ctx: { datasetIndex: number; dataIndex: number }) => {
            const i = ctx.dataIndex
            if (ctx.datasetIndex === 5) {
              const p = data?.con_recomendacion[i]
              return p ? `Con recomendación: ${num(p.valor)}` : ''
            }
            const p = puntos[i]
            return p
              ? `Sin intervención: ${num(p.valor)}  (${num(p.minimo)}–${num(
                  p.maximo,
                )}, conf. ${num(p.confianza * 100)}%)`
              : ''
          },
        },
      },
      hitos: { hitos: data?.hitos ?? [] },
    },
  }

  return (
    <Panel
      title={`Proyección de salud · Zona ${codigo}`}
      className="relative overflow-hidden shadow-[var(--shadow-pop)] lg:-translate-y-0.5"
      action={
        <span className="mono text-[11px] text-ink-3">
          hoy → +{horizonteDias} d
        </span>
      }
    >
      {/* the screen's one organic break — everything else stays orthogonal */}
      <div
        aria-hidden
        className="pointer-events-none absolute -right-24 -top-16 h-[22rem] w-[22rem]"
        style={{
          background:
            'radial-gradient(60% 55% at 55% 40%, rgba(210,226,241,0.95), rgba(210,226,241,0) 72%), radial-gradient(45% 60% at 30% 70%, rgba(223,234,243,0.7), rgba(223,234,243,0) 70%)',
          filter: 'blur(30px)',
        }}
      />
      <QueryState
        isLoading={q.isLoading}
        error={q.error}
        isEmpty={puntos.length === 0}
        emptyLabel="La zona no tiene historial suficiente para proyectar."
      >
        <div className="relative z-[1] flex flex-wrap items-end justify-between gap-x-6 gap-y-1">
          <div>
            <div
              className="mono font-semibold tracking-tight text-accent"
              style={{ fontSize: 'clamp(2.3rem, 4.6vw, 3.3rem)', lineHeight: 1 }}
            >
              {signed(animatedDiff, 1)}
              <span className="ml-1 text-[0.36em] font-bold text-ink-3">pts</span>
            </div>
            <p className="mt-0.5 max-w-[46ch] text-[12px] text-ink-2">
              diferencia proyectada a {horizonteDias} días si se sigue la
              recomendación de riego activa.
            </p>
          </div>
          <ul className="mono flex shrink-0 flex-col gap-1 text-[11px] text-ink-3">
            <li className="flex items-center gap-2">
              <span className="inline-block h-0.5 w-5 bg-accent" />
              Con recomendación aplicada
            </li>
            <li className="flex items-center gap-2">
              <span className="inline-block h-0 w-5 border-t-[1.5px] border-dashed border-ink-3" />
              Sin intervención
            </li>
          </ul>
        </div>

        <div className="relative z-[1] mt-3 h-[264px] sm:h-[300px]">
          <Line
            key={horizonteDias}
            data={chartData}
            options={options}
            plugins={[milestonePlugin]}
          />
        </div>
        <p className="relative z-[1] mt-2 text-[11px] text-ink-3">
          Banda sombreada = intervalo del modelo; se ensancha con el horizonte.
          La confianza cae con la distancia.
        </p>
      </QueryState>
    </Panel>
  )
}
