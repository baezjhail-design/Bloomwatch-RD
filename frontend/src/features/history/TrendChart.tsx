/**
 * Purpose: Time series of NDVI, soil moisture and temperature over the selected
 *          period. Moisture (%) and temperature (°C) share the left axis; NDVI
 *          (0-1) gets its own right axis so all three read at a useful scale.
 * Inputs:  SeriePunto[].
 * Outputs: A glass panel with a Chart.js line chart.
 */
import { Line } from 'react-chartjs-2'

import { Panel } from '@/components/ui/Panel'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { dateShort } from '@/lib/format'
import type { SeriePunto } from '@/lib/types'

interface TrendChartProps {
  series: SeriePunto[]
}

export function TrendChart({ series }: TrendChartProps) {
  const labels = series.map((p) => dateShort(p.fecha))

  const data = {
    labels,
    datasets: [
      {
        label: 'Humedad de suelo (%)',
        data: series.map((p) => p.humedad_suelo_pct),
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
        data: series.map((p) => p.temperatura_c),
        borderColor: '#a35c07',
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0.3,
        yAxisID: 'y',
      },
      {
        label: 'NDVI',
        data: series.map((p) => p.ndvi),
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
      yNdvi: baseScale({
        position: 'right',
        min: 0,
        max: 1,
        grid: { display: false },
      }),
    },
  })

  return (
    <Panel index="01" title="NDVI · Humedad · Temperatura">
      <div className="h-[300px]">
        <Line data={data} options={options} />
      </div>
    </Panel>
  )
}
