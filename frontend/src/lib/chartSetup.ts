/**
 * Purpose: Register the Chart.js pieces the app uses (once) and expose shared
 *          defaults so every chart reads as one instrument family — Fira Code
 *          tick labels, hairline grid, tight tooltips, the app's ink colours.
 * Inputs:  n/a (import for side effects + helpers).
 * Outputs: `chartFont`, `gridColor`, `baseScale()`, `baseOptions()`.
 */
import {
  BarController,
  BarElement,
  CategoryScale,
  Chart,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js'

Chart.register(
  LineController,
  BarController,
  LineElement,
  PointElement,
  BarElement,
  LinearScale,
  CategoryScale,
  Filler,
  Legend,
  Tooltip,
)

export const INK = '#1b2733'
export const INK_3 = '#5c6b76'
export const GRID = 'rgba(47, 93, 134, 0.12)'
export const CHART_FONT = {
  family: "'Fira Code', ui-monospace, Consolas, monospace",
  size: 11,
}

Chart.defaults.font.family = CHART_FONT.family
Chart.defaults.font.size = 11
Chart.defaults.color = INK_3

export function baseScale(overrides: Record<string, unknown> = {}) {
  return {
    grid: { color: GRID, drawTicks: false },
    border: { display: false },
    ticks: { font: CHART_FONT, color: INK_3, padding: 6 },
    ...overrides,
  }
}

export function baseOptions(overrides: Record<string, unknown> = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index' as const, intersect: false },
    plugins: {
      legend: {
        labels: { font: CHART_FONT, color: INK, boxWidth: 10, boxHeight: 10, usePointStyle: true },
      },
      tooltip: {
        backgroundColor: '#142230',
        titleFont: CHART_FONT,
        bodyFont: CHART_FONT,
        padding: 8,
        cornerRadius: 4,
        displayColors: true,
        boxWidth: 8,
        boxHeight: 8,
      },
    },
    ...overrides,
  }
}
