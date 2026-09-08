/**
 * Purpose: The left half of the access screen. A blueprint sheet of a farm
 *          plot: brand mark, a plotted-field line drawing, a surveyor's note
 *          that changes every few seconds, and three step ticks for
 *          credentials -> verify -> done. Deep blueprint blue against the app's
 *          light ground -- the one bold surface; everything else stays quiet.
 * Inputs:  `step` (1 | 2 | 3) to light the ticks.
 * Outputs: The <aside> panel. Collapses to a short band under 900px.
 */
import { useEffect, useState } from 'react'

const NOTES = [
  'Cada zona verde, medida y vigilada — no adivinada.',
  'La recomendación la da el modelo; la decisión, el profesional.',
  'Del satélite y el sensor de campo a una sola pantalla.',
  'Riesgo a 48 h antes de que la hoja lo muestre.',
]

export function BlueprintPanel({ step }: { step: 1 | 2 | 3 }) {
  const [note, setNote] = useState(0)

  useEffect(() => {
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    if (reduce) return
    const id = setInterval(() => setNote((n) => (n + 1) % NOTES.length), 5200)
    return () => clearInterval(id)
  }, [])

  const steps = ['Datos', 'Verificar', 'Listo']

  return (
    <aside className="relative flex flex-col justify-between overflow-hidden bg-accent-strong px-8 py-9 text-white max-[900px]:px-6 max-[900px]:py-6">
      {/* blueprint grid */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 opacity-[0.22]"
        style={{
          backgroundImage:
            'linear-gradient(rgba(255,255,255,.6) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.6) 1px, transparent 1px)',
          backgroundSize: '26px 26px',
        }}
      />
      {/* corner registration marks */}
      <RegMarks />

      <div className="relative flex items-center gap-2.5">
        <div className="grid size-8 place-items-center border-[1.5px] border-white/70">
          <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth={2}>
            <path d="M12 2v20M2 12h20M5 5l14 14M19 5L5 19" />
          </svg>
        </div>
        <div className="leading-tight">
          <div className="text-[13px] font-bold tracking-[0.06em]">BLOOM WATCH RD</div>
          <div className="mt-0.5 text-[10.5px] uppercase tracking-[0.14em] text-white/60">
            Módulo de visibilidad de cultivos
          </div>
        </div>
      </div>

      <div className="relative my-8 max-[900px]:hidden">
        <PlotDrawing />
      </div>

      <div className="relative max-[900px]:mt-2">
        <p
          key={note}
          className="min-h-[3.2em] max-w-[34ch] text-[15px] leading-relaxed text-white/90 max-[900px]:min-h-0 max-[900px]:text-[13px]"
        >
          {NOTES[note]}
        </p>

        <ol className="mt-6 flex items-center gap-3 text-[11px] max-[900px]:mt-3">
          {steps.map((label, i) => {
            const n = i + 1
            const done = n < step
            const active = n === step
            return (
              <li key={label} className="flex items-center gap-2">
                <span
                  className={[
                    'grid size-5 place-items-center border font-[Fira_Code,monospace] text-[10px]',
                    done
                      ? 'border-white bg-white text-accent-strong'
                      : active
                        ? 'border-white text-white'
                        : 'border-white/35 text-white/45',
                  ].join(' ')}
                >
                  {done ? '✓' : n}
                </span>
                <span className={active || done ? 'text-white/85' : 'text-white/45'}>
                  {label}
                </span>
                {i < steps.length - 1 && <span className="ml-1 text-white/25">·</span>}
              </li>
            )
          })}
        </ol>
      </div>
    </aside>
  )
}

function RegMarks() {
  const mark = 'absolute size-3 border-white/40'
  return (
    <div aria-hidden className="pointer-events-none absolute inset-3">
      <span className={`${mark} left-0 top-0 border-l border-t`} />
      <span className={`${mark} right-0 top-0 border-r border-t`} />
      <span className={`${mark} bottom-0 left-0 border-b border-l`} />
      <span className={`${mark} bottom-0 right-0 border-b border-r`} />
    </div>
  )
}

/** A surveyed parcel: outline, contour lines, a scale bar, a plant glyph. */
function PlotDrawing() {
  return (
    <svg viewBox="0 0 320 220" className="w-full max-w-[380px]" fill="none" aria-hidden>
      <g stroke="rgba(255,255,255,0.85)" strokeWidth="1.5">
        <path d="M24 40 L250 30 L296 150 L70 196 Z" />
        <path d="M24 40 L296 150" strokeDasharray="3 5" opacity="0.5" />
        <path d="M250 30 L70 196" strokeDasharray="3 5" opacity="0.5" />
      </g>
      <g stroke="rgba(255,255,255,0.45)" strokeWidth="1">
        <path d="M48 66 C120 58 200 70 268 108" />
        <path d="M44 96 C120 92 205 104 276 140" />
        <path d="M52 132 C128 128 200 138 262 168" />
      </g>
      {/* zone markers */}
      <g>
        <circle cx="110" cy="80" r="3.5" fill="#fff" />
        <circle cx="196" cy="96" r="3.5" fill="rgba(255,255,255,0.55)" />
        <circle cx="150" cy="140" r="3.5" fill="rgba(255,255,255,0.55)" />
      </g>
      {/* plant glyph */}
      <g stroke="#fff" strokeWidth="1.5" strokeLinecap="round">
        <path d="M250 170 V138" />
        <path d="M250 150 C238 146 232 134 234 124 C246 128 252 140 250 150 Z" fill="rgba(255,255,255,0.15)" />
        <path d="M250 156 C262 152 268 140 266 130 C254 134 248 146 250 156 Z" fill="rgba(255,255,255,0.15)" />
      </g>
      {/* scale bar */}
      <g stroke="rgba(255,255,255,0.7)" strokeWidth="1">
        <path d="M24 208 H84" />
        <path d="M24 204 V212 M54 205 V211 M84 204 V212" />
      </g>
      <text x="90" y="212" fill="rgba(255,255,255,0.6)" fontSize="9" fontFamily="Fira Code, monospace">
        ~2 ha
      </text>
    </svg>
  )
}
