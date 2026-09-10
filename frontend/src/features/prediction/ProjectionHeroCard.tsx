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
import { useCountUp } from './useCountUp'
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

  const chartData = {
    labels,
    datasets: [
      {
        label: 'Banda alta',
        data: puntos.map((p) => p.maximo),
        borderColor: 'transparent',
        pointRadius: 0,
        fill: '+1',
        backgroundColor: 'rgba(47, 93, 134, 0.10)',
      },
      {
        label: 'Banda baja',
        data: puntos.map((p) => p.minimo),
        borderColor: 'transparent',
        pointRadius: 0,
        fill: false,
      },
      {
        label: 'Sin intervención',
        data: puntos.map((p) => p.valor),
        borderColor: '#5c6b76',
        borderWidth: 1.5,
        borderDash: [5, 4],
        pointRadius: 0,
        tension: 0.25,
      },
      {
        label: 'Con recomendación aplicada',
        data: (data?.con_recomendacion ?? []).map((p) => p.valor),
        borderColor: '#2f5d86',
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0.25,
        fill: 2,
        backgroundColor: 'rgba(47, 93, 134, 0.14)',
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
            maxTicksLimit: 7,
            callback(_v: unknown, i: number) {
              const d = labels[i]
              return d != null && (d === 1 || d % Math.ceil(horizonteDias / 6) === 0)
                ? `+${d} d`
                : ''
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
        callbacks: {
          title: (items: { label: string }[]) => `Día +${items[0]?.label ?? ''}`,
          label: (ctx: { datasetIndex: number; dataIndex: number }) => {
            const i = ctx.dataIndex
            if (ctx.datasetIndex === 3) {
              const p = data?.con_recomendacion[i]
              return p ? `Con recomendación: ${num(p.valor)}` : ''
            }
            if (ctx.datasetIndex === 2) {
              const p = puntos[i]
              return p
                ? `Sin intervención: ${num(p.valor)}  (${num(p.minimo)}–${num(
                    p.maximo,
                  )}, conf. ${num(p.confianza * 100)}%)`
                : ''
            }
            return ''
          },
        },
      },
      hitos: { hitos: data?.hitos ?? [] },
    },
  }

  return (
    <Panel
      title={`Proyección de salud · Zona ${codigo}`}
      className="relative overflow-hidden"
      action={
        <span className="mono text-[11px] text-ink-3">
          hoy → +{horizonteDias} d
        </span>
      }
    >
      {/* one organic break in an otherwise orthogonal screen */}
      <div
        aria-hidden
        className="pointer-events-none absolute -right-16 -top-10 h-64 w-64 rounded-full"
        style={{
          background:
            'radial-gradient(circle at 40% 40%, rgba(223,234,243,0.9), rgba(223,234,243,0) 70%)',
          filter: 'blur(38px)',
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
              style={{ fontSize: 'clamp(2rem, 4vw, 2.9rem)', lineHeight: 1 }}
            >
              {signed(animatedDiff, 1)}
              <span className="ml-1 text-[0.42em] font-bold text-ink-3">pts</span>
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

        <div className="relative z-[1] mt-3 h-[300px] sm:h-[360px]">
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
