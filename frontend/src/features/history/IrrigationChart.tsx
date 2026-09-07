/**
 * Purpose: Irrigation activity per day over the period — bars for the applied
 *          dose (L/m²), with the event count labelled on each bar via the
 *          tooltip.
 * Inputs:  RiegoDia[].
 * Outputs: A glass panel with a Chart.js bar chart.
 */
import type { TooltipItem } from 'chart.js'
import { Bar } from 'react-chartjs-2'

import { Panel } from '@/components/ui/Panel'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { dateShort } from '@/lib/format'
import type { RiegoDia } from '@/lib/types'

interface IrrigationChartProps {
  dias: RiegoDia[]
}

export function IrrigationChart({ dias }: IrrigationChartProps) {
  const data = {
    labels: dias.map((d) => dateShort(d.fecha)),
    datasets: [
      {
        label: 'Lámina aplicada (L/m²)',
        data: dias.map((d) => d.dosis_total_l_m2),
        backgroundColor: '#2f5d86',
        hoverBackgroundColor: '#24486a',
        borderRadius: 3,
        maxBarThickness: 26,
      },
    ],
  }

  const options = baseOptions({
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          afterBody: (items: TooltipItem<'bar'>[]) => {
            const day = dias[items[0]?.dataIndex ?? 0]
            return day ? `${day.eventos} evento${day.eventos === 1 ? '' : 's'} de riego` : ''
          },
        },
      },
    },
    scales: {
      x: baseScale({ grid: { display: false } }),
      y: baseScale({ suggestedMin: 0, title: { display: true, text: 'L/m²', color: '#5c6b76' } }),
    },
  })

  return (
    <Panel index="02" title="Riego por día">
      <div className="h-[240px]">
        <Bar data={data} options={options} />
      </div>
    </Panel>
  )
}
