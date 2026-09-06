/**
 * Purpose: Small inline-SVG donut for categorical distributions (zone states).
 *          Kept dependency-free — Chart.js is reserved for the time-series
 *          screens. Honors prefers-reduced-motion via CSS (no JS animation).
 * Inputs:  `segments` (value + colour), `total` shown in the hole, `label`.
 * Outputs: An <svg> element, 128×128, scalable.
 */
export interface DonutSegment {
  key: string
  value: number
  color: string
}

interface DonutProps {
  segments: DonutSegment[]
  centerValue: string
  centerLabel: string
  size?: number
}

export function Donut({ segments, centerValue, centerLabel, size = 128 }: DonutProps) {
  const radius = 52
  const circumference = 2 * Math.PI * radius
  const total = segments.reduce((sum, s) => sum + s.value, 0) || 1

  const arcs = segments.map((s, i) => {
    const priorValue = segments.slice(0, i).reduce((sum, p) => sum + p.value, 0)
    const length = (s.value / total) * circumference
    return {
      ...s,
      dasharray: `${length} ${circumference - length}`,
      dashoffset: -(priorValue / total) * circumference,
    }
  })

  return (
    <svg viewBox="0 0 128 128" width={size} height={size} role="img" aria-label={centerLabel}>
      <circle cx="64" cy="64" r={radius} fill="none" stroke="#eef2f5" strokeWidth="11" />
      {arcs.map((a) => (
        <circle
          key={a.key}
          cx="64"
          cy="64"
          r={radius}
          fill="none"
          stroke={a.color}
          strokeWidth="11"
          strokeDasharray={a.dasharray}
          strokeDashoffset={a.dashoffset}
          transform="rotate(-90 64 64)"
        />
      ))}
      <text
        x="64"
        y="60"
        textAnchor="middle"
        className="mono"
        fontSize="21"
        fontWeight="700"
        fill="#1b2733"
      >
        {centerValue}
      </text>
      <text x="64" y="77" textAnchor="middle" fontSize="11" fill="#5c6b76" letterSpacing="1">
        {centerLabel}
      </text>
    </svg>
  )
}
