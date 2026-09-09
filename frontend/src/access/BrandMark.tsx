/**
 * Purpose: The official Bloom Watch RD mark — a concentric surveyor's target, a
 *          tilted orbit with a trail, and a three-leaf seedling — as inline SVG.
 *          Monochrome (inherits `currentColor`) so it renders white on the
 *          access panel; the seedling keeps a faint signal-green fill.
 * Inputs:  className for sizing/colour; title for the accessible label.
 * Outputs: An <svg>.
 */

interface Props {
  className?: string
  title?: string
}

export function BrandMark({ className, title = 'Bloom Watch RD' }: Props) {
  return (
    <svg viewBox="0 0 44 44" className={className} fill="none" role="img" aria-label={title}>
      <g stroke="currentColor" strokeLinecap="round">
        <circle
          cx="22"
          cy="20"
          r="16"
          strokeOpacity="0.8"
          strokeWidth="1.5"
          strokeDasharray="34 12"
        />
        <ellipse
          cx="22"
          cy="20"
          rx="18"
          ry="7.5"
          strokeOpacity="0.55"
          strokeWidth="1.3"
          transform="rotate(-22 22 20)"
        />
        <path d="M22 6 V11 M22 29 V34 M6 20 H11 M33 20 H38" strokeOpacity="0.7" strokeWidth="1.6" />
        <path d="M22 32 V9" strokeWidth="1.6" />
      </g>
      <path
        d="M22 30 C15 23 16 14 22 8 C28 14 29 23 22 30 Z"
        fill="rgba(126,224,166,0.28)"
        stroke="currentColor"
        strokeWidth="1.5"
      />
      <path
        d="M22 25 C14 24 10 19 9 13 C16 13 21 18 22 25 Z"
        fill="none"
        stroke="currentColor"
        strokeOpacity="0.85"
        strokeWidth="1.4"
      />
      <path
        d="M22 22 C30 21 34 16 35 10 C28 10 23 15 22 22 Z"
        fill="none"
        stroke="currentColor"
        strokeOpacity="0.85"
        strokeWidth="1.4"
      />
    </svg>
  )
}
