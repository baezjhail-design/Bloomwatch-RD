/**
 * Purpose: Single-value radial gauge (inline SVG) for a percentage such as
 *          sensor coverage. Dependency-free, like Donut.
 * Inputs:  `value` 0..100, `size`.
 * Outputs: An <svg> element with the value centered.
 */
interface RadialGaugeProps {
  value: number
  size?: number
}

export function RadialGauge({ value, size = 104 }: RadialGaugeProps) {
  const radius = 42
  const circumference = 2 * Math.PI * radius
  const clamped = Math.max(0, Math.min(100, value))
  const filled = (clamped / 100) * circumference

  return (
    <svg
      viewBox="0 0 104 104"
      width={size}
      height={size}
      role="img"
      aria-label={`${Math.round(clamped)} por ciento`}
    >
      <circle cx="52" cy="52" r={radius} fill="none" stroke="#eef2f5" strokeWidth="9" />
      <g stroke="#c3ccd4" strokeWidth="1">
        <line x1="52" y1="6" x2="52" y2="12" />
        <line x1="98" y1="52" x2="92" y2="52" />
        <line x1="52" y1="98" x2="52" y2="92" />
        <line x1="6" y1="52" x2="12" y2="52" />
      </g>
      <circle
        cx="52"
        cy="52"
        r={radius}
        fill="none"
        stroke="#2f5d86"
        strokeWidth="9"
        strokeLinecap="butt"
        strokeDasharray={`${filled} ${circumference - filled}`}
        transform="rotate(-90 52 52)"
      />
      <text
        x="52"
        y="57"
        textAnchor="middle"
        className="mono"
        fontSize="17"
        fontWeight="700"
        fill="#1b2733"
      >
        {Math.round(clamped)}%
      </text>
    </svg>
  )
}
