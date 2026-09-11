/**
 * Purpose: The single what-if module (Parte D) — replaces the old separate
 *          "riesgo de desperdicio por lluvia" and "simulador — qué pasaría si"
 *          cards. A manual-dose slider drives a projected soil-moisture curve
 *          that already has the expected rain folded in; the waste verdict is
 *          one integrated sentence, not a second card. At the foot, the
 *          simulated zone's actual active recommendation — approve / discard —
 *          so the read-only exploration above is visibly tied to the one real
 *          decision a professional can make.
 * Inputs:  the zone list, the simulated zone + setter, the screen horizonte.
 * Outputs: A glass panel: zone picker, dose slider, curve, verdict, approval.
 */
import { useState } from 'react'
import { Line } from 'react-chartjs-2'

import { ApproveDialog } from '@/features/recommendations/ApproveDialog'
import { Button } from '@/components/ui/Button'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { cn } from '@/lib/cn'
import { num } from '@/lib/format'
import type { Horizonte, Recomendacion } from '@/lib/types'
import {
  useApproveRecomendacion,
  useDiscardRecomendacion,
  useZonaRecomendacion,
} from '@/hooks/useRecomendaciones'
import { useSimulacion } from '@/hooks/useRiesgo'

interface SimulatorCardProps {
  zonas: string[]
  zona: string | null
  onZona: (codigo: string) => void
  horizonte: Horizonte
}

export function SimulatorCard({ zonas, zona, onZona, horizonte }: SimulatorCardProps) {
  const simHorizonte = horizonte === '24h' ? '7d' : horizonte
  const [dosis, setDosis] = useState(2.0)
  const dosisQuery = Math.round(dosis * 2) / 2

  const sim = useSimulacion(zona, dosisQuery, simHorizonte)
  const rec = useZonaRecomendacion(zona)
  const approve = useApproveRecomendacion()
  const discard = useDiscardRecomendacion()
  const [approving, setApproving] = useState<Recomendacion | null>(null)

  const puntos = sim.data?.puntos ?? []

  const chartData = {
    labels: puntos.map((p) => p.dia),
    datasets: [
      {
        label: 'Máximo',
        data: puntos.map((p) => p.maximo),
        borderColor: 'transparent',
        pointRadius: 0,
        fill: '+1',
        backgroundColor: 'rgba(47,93,134,0.12)',
      },
      { label: 'Mínimo', data: puntos.map((p) => p.minimo), borderColor: 'transparent', pointRadius: 0, fill: false },
      {
        label: 'Humedad simulada',
        data: puntos.map((p) => p.humedad_pct),
        borderColor: sim.data?.desperdicio ? '#a35c07' : '#2f5d86',
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0.25,
      },
    ],
  }

  const chartOptions = baseOptions({
    animation: { duration: 220, easing: 'easeOutCubic' },
    plugins: {
      legend: { display: false },
      tooltip: {
        animation: { duration: 160 },
        filter: (ctx: { datasetIndex: number }) => ctx.datasetIndex === 2,
        callbacks: {
          title: (items: { label: string }[]) => `Día +${items[0]?.label ?? ''}`,
          label: (ctx: { dataIndex: number }) => {
            const p = puntos[ctx.dataIndex]
            return p ? `${num(p.humedad_pct)}%  (${num(p.minimo)}–${num(p.maximo)}%)` : ''
          },
        },
      },
    },
    scales: {
      x: baseScale({ grid: { display: false } }),
      y: baseScale({ min: 0, max: 100, ticks: { stepSize: 25 } }),
    },
  })

  const activeRec = rec.data && !rec.data.aprobada && !rec.data.descartada ? rec.data : null

  return (
    <Panel
      title="Simulador de riego"
      action={
        <label className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
          Zona
          <select
            value={zona ?? ''}
            onChange={(e) => onZona(e.target.value)}
            className="mono rounded-[7px] border border-hair-2 bg-panel-2 px-2 py-1 text-[12px] font-semibold text-ink transition-colors duration-150 ease-[var(--ease)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
          >
            {zonas.map((z) => (
              <option key={z} value={z}>
                {z}
              </option>
            ))}
          </select>
        </label>
      }
    >
      <div className="flex flex-col gap-3">
        <div>
          <div className="flex items-baseline justify-between">
            <label htmlFor="dosis-slider" className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">
              Dosis manual
            </label>
            <span className="mono text-[13px] font-bold text-ink">{num(dosis, 1)} L/m²</span>
          </div>
          <input
            id="dosis-slider"
            type="range"
            min={0}
            max={8}
            step={0.1}
            value={dosis}
            onChange={(e) => setDosis(Number(e.target.value))}
            className="mt-1.5 w-full accent-[#2f5d86]"
          />
          {sim.data && (
            <button
              type="button"
              onClick={() => setDosis(sim.data!.dosis_sugerida)}
              className="mt-1 text-[10.5px] text-accent underline decoration-dotted underline-offset-2 transition-colors duration-150 ease-[var(--ease)] hover:text-accent-strong"
            >
              usar dosis sugerida ({num(sim.data.dosis_sugerida, 1)} L/m²)
            </button>
          )}
        </div>

        <QueryState isLoading={sim.isLoading} error={sim.error} isEmpty={puntos.length === 0}>
          <div className="h-[190px]">
            <Line data={chartData} options={chartOptions} />
          </div>

          {sim.data && (
            <p
              className={cn(
                'mt-2 rounded-[6px] border px-2.5 py-1.5 text-[11.5px] font-medium',
                sim.data.desperdicio
                  ? 'border-warn-line bg-warn-tint text-warn'
                  : 'border-ok-line bg-ok-tint text-ok',
              )}
            >
              {sim.data.mensaje}{' '}
              <span className="mono text-[10.5px] opacity-80">
                (lluvia esperada en el horizonte: {num(sim.data.lluvia_mm_horizonte, 1)} mm)
              </span>
            </p>
          )}
        </QueryState>

        <div className="mt-1 border-t border-hair pt-3">
          <h4 className="mb-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
            Recomendación activa de esta zona
          </h4>
          <QueryState isLoading={rec.isLoading} error={rec.error}>
            {activeRec ? (
              <div className="rounded-[7px] border border-hair bg-panel-2 px-3 py-2.5">
                <p className="text-[12.5px] font-semibold text-ink">{activeRec.accion}</p>
                <p className="mt-1 text-[11.5px] text-ink-3">{activeRec.leyenda}</p>
                <div className="mt-2.5 flex flex-wrap gap-2">
                  <Button
                    variant="primary"
                    onClick={() => setApproving(activeRec)}
                    disabled={approve.isPending || discard.isPending}
                  >
                    Aprobar
                  </Button>
                  <Button
                    variant="ghost"
                    onClick={() => discard.mutate(activeRec.id)}
                    disabled={approve.isPending || discard.isPending}
                  >
                    Descartar
                  </Button>
                </div>
              </div>
            ) : (
              <p className="text-[12px] text-ink-3">
                Sin recomendación activa para esta zona ahora mismo. Este simulador es de
                sólo lectura — no genera ni envía nada por sí mismo.
              </p>
            )}
          </QueryState>
        </div>
      </div>

      <ApproveDialog
        rec={approving}
        onClose={() => setApproving(null)}
        onApproved={() => setApproving(null)}
        approve={approve}
      />
    </Panel>
  )
}
