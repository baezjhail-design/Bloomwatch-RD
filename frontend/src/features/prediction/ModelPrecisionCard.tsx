/**
 * Purpose: Honesty about the forecast — what the model predicted 3 days out vs
 *          what actually happened, for the last two weeks, plus a single
 *          plain-language error figure. This is what earns the rest of the
 *          screen its credibility.
 * Inputs:  the zone code.
 * Outputs: A glass panel with a predicted-vs-real Chart.js line + one stat.
 */
import '@/lib/chartSetup'

import { Line } from 'react-chartjs-2'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { dateShort, num } from '@/lib/format'

import { progressiveLineAnimation } from './chartMotion'
import { useCountUp } from '@/hooks/useCountUp'
import { usePrecisionHistorica } from '@/hooks/usePrediccion'

interface ModelPrecisionCardProps {
  codigo: string
}

export function ModelPrecisionCard({ codigo }: ModelPrecisionCardProps) {
  const q = usePrecisionHistorica(codigo, 14)
  const puntos = q.data?.puntos ?? []
  const err = useCountUp(q.data?.error_promedio_pct ?? 0, { decimals: 0 })

  const chartData = {
    labels: puntos.map((p) => dateShort(p.fecha)),
    datasets: [
      {
        label: 'Real',
        data: puntos.map((p) => p.real),
        borderColor: '#1c7a43',
        backgroundColor: 'rgba(28, 122, 67, 0.10)',
        borderWidth: 2,
        pointRadius: 0,
        tension: 0.3,
        fill: true,
      },
      {
        label: 'Predicho',
        data: puntos.map((p) => p.predicho),
        borderColor: '#2f5d86',
        borderWidth: 1.5,
        borderDash: [5, 4],
        pointRadius: 0,
        tension: 0.3,
      },
    ],
  }

  const options = baseOptions({
    animations: progressiveLineAnimation(),
    plugins: {
      legend: {
        display: true,
        position: 'bottom' as const,
        labels: { boxWidth: 10, boxHeight: 2, font: { size: 10 } },
      },
      tooltip: { animation: { duration: 160 } },
    },
    scales: {
      x: baseScale({ grid: { display: false }, ticks: { maxTicksLimit: 5 } }),
      y: baseScale({ min: 0, max: 100, ticks: { stepSize: 25 } }),
    },
  })

  return (
    <Panel title={`Precisión del modelo · Zona ${codigo}`}>
      <QueryState isLoading={q.isLoading} error={q.error} isEmpty={puntos.length === 0}>
        <p className="text-[12px] text-ink-2">
          <span className="mono text-[22px] font-semibold text-ink">
            {num(err)}%
          </span>{' '}
          error medio en la proyección a 3 días, últimas 2 semanas.
        </p>
        <div className="mt-2 h-[190px]">
          <Line data={chartData} options={options} />
        </div>
      </QueryState>
    </Panel>
  )
}
