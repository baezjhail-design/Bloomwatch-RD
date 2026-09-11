/**
 * Purpose: A shared continuous colour ramp (ok -> warn -> crit) for
 *          intensity readouts that are NOT a three-state verdict — the
 *          drought heatmap and the risk board's severity bars both need
 *          "how much", not "which bucket", so they read differently from
 *          ESTADO_META's discrete optimo/atencion/critico language (that
 *          stays exclusive to actual state chips and the SCADA grid).
 * Inputs:  a 0..1 value.
 * Outputs: rgb() strings for fill and line/text use.
 */
const TINT_STOPS: readonly [number, number, number][] = [
  [227, 241, 232], // ok-tint  #e3f1e8
  [248, 235, 214], // warn-tint #f8ebd6
  [248, 225, 222], // crit-tint #f8e1de
]
const LINE_STOPS: readonly [number, number, number][] = [
  [28, 122, 67], // ok
  [163, 92, 7], // warn
  [176, 42, 31], // crit
]

function lerp(a: number, b: number, t: number): number {
  return Math.round(a + (b - a) * t)
}

function ramp(stops: readonly [number, number, number][], t: number): string {
  const clamped = Math.max(0, Math.min(1, t))
  const segment = clamped * (stops.length - 1)
  const i = Math.min(stops.length - 2, Math.floor(segment))
  const localT = segment - i
  const [r1, g1, b1] = stops[i]
  const [r2, g2, b2] = stops[i + 1]
  return `rgb(${lerp(r1, r2, localT)}, ${lerp(g1, g2, localT)}, ${lerp(b1, b2, localT)})`
}

/** Pale fill for a cell/track background. */
export function intensityTint(t: number): string {
  return ramp(TINT_STOPS, t)
}

/** Saturated colour for text, borders, and bar fills. */
export function intensityLine(t: number): string {
  return ramp(LINE_STOPS, t)
}
