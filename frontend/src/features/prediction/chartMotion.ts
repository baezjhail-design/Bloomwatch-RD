/**
 * Purpose: Chart.js animation fragments for the Prediction screen, kept
 *          framework-agnostic — plain option objects the caller merges into
 *          baseOptions(): a progressive left-to-right "draw" for line charts
 *          and a soft tooltip fade-in. The progressive draw collapses to {}
 *          under prefers-reduced-motion so charts appear fully rendered.
 * Inputs:  n/a (pure helpers).
 * Outputs: progressiveLineAnimation(), softTooltip.
 */

interface AnimScale {
  getBasePixel?: () => number
  getPixelForValue: (value: number) => number
}

interface AnimContext {
  type?: string
  mode?: string
  index?: number
  xStarted?: boolean
  yStarted?: boolean
  chart?: { scales: Record<string, AnimScale | undefined> }
}

function prefersReducedMotion(): boolean {
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
}

/**
 * A Chart.js `animations` options object that draws a line chart progressively:
 * each point sweeps in left-to-right (`x`) while rising from the scale base
 * (`y`), using the app's easing — the `--ease` token maps to Chart.js's
 * `easeOutCubic`. Returns `{}` when reduced motion is requested.
 *
 * Merge into `baseOptions({ animations: progressiveLineAnimation() })`.
 */
export function progressiveLineAnimation(): Record<string, unknown> {
  if (prefersReducedMotion()) return {}

  const DURATION_MS = 900
  const STAGGER_MS = 14

  return {
    x: {
      type: 'number',
      easing: 'easeOutCubic',
      duration: DURATION_MS,
      from: NaN, // point is skipped until its turn → line grows from the left
      delay(ctx: AnimContext): number {
        if (ctx.type !== 'data' || ctx.xStarted) return 0
        ctx.xStarted = true
        return (ctx.index ?? 0) * STAGGER_MS
      },
    },
    y: {
      type: 'number',
      easing: 'easeOutCubic',
      duration: DURATION_MS,
      from(ctx: AnimContext): number | undefined {
        const scale = ctx.chart?.scales.y
        if (!scale) return undefined
        return scale.getBasePixel ? scale.getBasePixel() : scale.getPixelForValue(0)
      },
      delay(ctx: AnimContext): number {
        if (ctx.type !== 'data' || ctx.yStarted) return 0
        ctx.yStarted = true
        return (ctx.index ?? 0) * STAGGER_MS
      },
    },
  }
}

/** Tooltip fade-in fragment — merge into `baseOptions()` overrides. */
export const softTooltip = {
  plugins: { tooltip: { animation: { duration: 160 } } },
}
