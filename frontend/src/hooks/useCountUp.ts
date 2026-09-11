/**
 * Purpose: Animate a number from 0 up to a target once on mount, over ~700 ms
 *          with the app's easing token, for oversized stat readouts (the
 *          Prediction screen's projected difference / yield proxy / model
 *          error; the Riesgos screen's KPI header). Honours
 *          prefers-reduced-motion by snapping straight to the final value with
 *          no animation.
 * Inputs:  the target number; optional { durationMs, decimals }.
 * Outputs: the current animated number, re-rendered each frame until settled.
 */
import { useEffect, useRef, useState } from 'react'

interface CountUpOptions {
  durationMs?: number
  decimals?: number
}

const DEFAULT_DURATION_MS = 700

// The --ease design token: cubic-bezier(0.22, 0.61, 0.36, 1).
const EASE: readonly [number, number, number, number] = [0.22, 0.61, 0.36, 1]

/** Evaluate a CSS-style cubic-bezier(p1x, p1y, p2x, p2y) easing at progress x. */
function cubicBezier(
  p1x: number,
  p1y: number,
  p2x: number,
  p2y: number,
  x: number,
): number {
  if (x <= 0) return 0
  if (x >= 1) return 1

  const cx = 3 * p1x
  const bx = 3 * (p2x - p1x) - cx
  const ax = 1 - cx - bx
  const cy = 3 * p1y
  const by = 3 * (p2y - p1y) - cy
  const ay = 1 - cy - by

  const sampleX = (t: number) => ((ax * t + bx) * t + cx) * t
  const sampleDerivativeX = (t: number) => (3 * ax * t + 2 * bx) * t + cx

  // Newton–Raphson: solve sampleX(t) === x, then read the y curve at that t.
  let t = x
  for (let i = 0; i < 8; i += 1) {
    const error = sampleX(t) - x
    if (Math.abs(error) < 1e-5) break
    const derivative = sampleDerivativeX(t)
    if (Math.abs(derivative) < 1e-6) break
    t -= error / derivative
  }

  return ((ay * t + by) * t + cy) * t
}

function prefersReducedMotion(): boolean {
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true
}

export function useCountUp(target: number, opts: CountUpOptions = {}): number {
  const { durationMs = DEFAULT_DURATION_MS, decimals = 0 } = opts
  const reduced = prefersReducedMotion()

  const round = (n: number): number => {
    const factor = 10 ** decimals
    return Math.round(n * factor) / factor
  }

  const [value, setValue] = useState<number>(() => (reduced ? round(target) : 0))
  const frameRef = useRef<number | null>(null)

  useEffect(() => {
    if (reduced) {
      setValue(round(target))
      return
    }

    const start = performance.now()

    const tick = (now: number): void => {
      const progress = durationMs > 0 ? Math.min(1, (now - start) / durationMs) : 1
      const eased = cubicBezier(EASE[0], EASE[1], EASE[2], EASE[3], progress)
      setValue(round(target * eased))
      if (progress < 1) {
        frameRef.current = requestAnimationFrame(tick)
      }
    }

    frameRef.current = requestAnimationFrame(tick)

    return () => {
      if (frameRef.current != null) cancelAnimationFrame(frameRef.current)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target, durationMs, decimals, reduced])

  return value
}
