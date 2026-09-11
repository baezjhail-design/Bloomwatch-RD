/**
 * Purpose: The day-by-day detail that used to sit permanently on screen as its
 *          own "plan vs ejecutado" card — now opt-in, opened from a row of the
 *          risk board or a heatmap cell. Bars of recommended-vs-executed dose,
 *          the water-balance deficit trend, and (if any) the zone's recurrence
 *          pattern in one place.
 * Inputs:  the open zone code (or null = closed) and the active horizonte.
 * Outputs: A right-side Drawer.
 */
import type { TooltipItem } from 'chart.js'
import { Bar, Line } from 'react-chartjs-2'

import { Drawer } from '@/components/ui/Drawer'
import { QueryState } from '@/components/ui/QueryState'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { dateShort, num } from '@/lib/format'
import type { Horizonte } from '@/lib/types'
import { useRiesgoDetalle } from '@/hooks/useRiesgo'

const TIPO_LABEL: Record<string, string> = {
  sub_riego: 'Sub-riego',
  sobre_riego: 'Sobre-riego',
  estres_termico: 'Estrés térmico',
}

interface ZoneRiskDrawerProps {
  codigo: string | null
  horizonte: Horizonte
  onClose: () => void
}

export function ZoneRiskDrawer({ codigo, horizonte, onClose }: ZoneRiskDrawerProps) {
  const q = useRiesgoDetalle(codigo, horizonte)
  const data = q.data

  const planData = {
    labels: (data?.plan_vs_ejecutado ?? []).map((d) => dateShort(d.fecha)),
    datasets: [
      {
        label: 'Recomendada (L/m²)',
        data: (data?.plan_vs_ejecutado ?? []).map((d) => d.recomendada_l_m2),
        backgroundColor: 'rgba(47,93,134,0.35)',
        borderRadius: 3,
        maxBarThickness: 18,
      },
      {
        label: 'Ejecutada (L/m²)',
        data: (data?.plan_vs_ejecutado ?? []).map((d) => d.ejecutada_l_m2),
        backgroundColor: '#2f5d86',
        borderRadius: 3,
        maxBarThickness: 18,
      },
    ],
  }

  const planOptions = baseOptions({
    scales: {
      x: baseScale({ grid: { display: false } }),
      y: baseScale({ suggestedMin: 0 }),
    },
  })

  const balanceData = {
    labels: (data?.balance_hidrico ?? []).map((d) => dateShort(d.fecha)),
    datasets: [
      {
        label: 'Déficit acumulado (mm)',
        data: (data?.balance_hidrico ?? []).map((d) => d.deficit_acum_mm),
        borderColor: '#b02a1f',
        backgroundColor: 'rgba(176,42,31,0.1)',
        fill: true,
        borderWidth: 2,
        pointRadius: 0,
        tension: 0.25,
      },
    ],
  }

  const balanceOptions = baseOptions({
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          afterBody: (items: TooltipItem<'line'>[]) => {
            const d = data?.balance_hidrico[items[0]?.dataIndex ?? 0]
            return d ? `demanda ${num(d.demanda_mm, 1)} mm · aporte ${num(d.aporte_mm, 1)} mm` : ''
          },
        },
      },
    },
    scales: {
      x: baseScale({ grid: { display: false } }),
      y: baseScale({}),
    },
  })

  const rec = data?.reincidencia

  return (
    <Drawer
      open={codigo != null}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
      title={`Zona ${codigo ?? ''} · detalle de riesgo`}
      description="Plan vs. ejecutado día a día, balance hídrico y reincidencia. Este nivel de detalle es opcional — el tablero ya resume lo esencial."
    >
      <QueryState isLoading={q.isLoading} error={q.error}>
        {data && (
          <div className="flex flex-col gap-5">
            <section>
              <h4 className="mb-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
                Plan vs. ejecutado
              </h4>
              <div className="h-[180px]">
                <Bar data={planData} options={planOptions} />
              </div>
            </section>

            <section>
              <h4 className="mb-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
                Balance hídrico
              </h4>
              <div className="h-[160px]">
                <Line data={balanceData} options={balanceOptions} />
              </div>
            </section>

            <section>
              <h4 className="mb-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
                Reincidencia
              </h4>
              {rec ? (
                <div className="rounded-[7px] border border-hair bg-panel-2 px-3 py-2.5">
                  <p className="text-[12.5px] text-ink">
                    <span className="font-bold">{TIPO_LABEL[rec.tipo] ?? rec.tipo}</span> —
                    {' '}
                    {rec.conteo} ocurrencias, tendencia {rec.tendencia}.{' '}
                    <span className="mono text-[11px] text-ink-3">
                      ({rec.clasificacion === 'hardware' ? 'posible falla de sensor/dispositivo' : 'manejo agronómico'})
                    </span>
                  </p>
                  <p className="mono mt-1 text-[10.5px] text-ink-3">
                    {rec.ocurrencias.map((f) => dateShort(f)).join(' · ')}
                  </p>
                </div>
              ) : (
                <p className="text-[12px] text-ink-3">
                  Sin patrón recurrente detectado en esta zona.
                </p>
              )}
            </section>

            <p className="mono text-[10.5px] text-ink-4">
              generado {new Date(data.generado_en).toLocaleString('es-DO')}
            </p>
          </div>
        )}
      </QueryState>
    </Drawer>
  )
}
