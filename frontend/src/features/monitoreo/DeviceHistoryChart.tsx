/**
 * Purpose: The selected device's zone over time — same series the History &
 *          Trends screen already charts (humidity/temperature share the left
 *          axis, NDVI gets its own right axis), scoped to this one zone so a
 *          reading that looks odd in the raw-telemetry panel can be read
 *          against its own recent trend.
 * Inputs:  SeriePunto[] (DispositivoDetalle.historial).
 * Outputs: A glass panel with a Chart.js line chart.
 */
import { Line } from 'react-chartjs-2'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { dateShort } from '@/lib/format'
import type { SeriePunto } from '@/lib/types'

interface DeviceHistoryChartProps {
  historial: SeriePunto[]
  isLoading: boolean
  error: unknown
}

export function DeviceHistoryChart({ historial, isLoading, error }: DeviceHistoryChartProps) {
  const labels = historial.map((p) => dateShort(p.fecha))

  const data = {
    labels,
    datasets: [
      {
        label: 'Humedad de suelo (%)',
        data: historial.map((p) => p.humedad_suelo_pct),
        borderColor: '#2f5d86',
        backgroundColor: 'rgba(47,93,134,0.12)',
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0.3,
        fill: true,
        yAxisID: 'y',
      },
      {
        label: 'Temperatura (°C)',
        data: historial.map((p) => p.temperatura_c),
        borderColor: '#a35c07',
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0.3,
        yAxisID: 'y',
      },
      {
        label: 'NDVI',
        data: historial.map((p) => p.ndvi),
        borderColor: '#1c7a43',
        borderWidth: 2,
        borderDash: [4, 3],
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0.3,
        yAxisID: 'yNdvi',
      },
    ],
  }

  const options = baseOptions({
    scales: {
      x: baseScale({ grid: { display: false } }),
      y: baseScale({ position: 'left', suggestedMin: 0, suggestedMax: 80 }),
      yNdvi: baseScale({ position: 'right', min: 0, max: 1, grid: { display: false } }),
    },
  })

  return (
    <Panel title="Historial de la zona">
      <QueryState isLoading={isLoading} error={error} isEmpty={historial.length === 0}>
        <div className="h-[280px]">
          <Line data={data} options={options} />
        </div>
      </QueryState>
    </Panel>
  )
}
