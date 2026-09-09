/**
 * Purpose: The left half of the access screen. A translucent accent-glass sheet
 *          over the drifting field: the official mark, an animated SVG vignette
 *          that changes with each surveyor's note, the note itself centred right
 *          below it, pager dots, and three step ticks (credentials → verify →
 *          done). Deep blueprint blue against the app's light ground.
 * Inputs:  `step` (1 | 2 | 3) to light the ticks.
 * Outputs: The <aside> panel. Collapses to a short band under 900px.
 */
import { useEffect, useState } from 'react'

import { cn } from '@/lib/cn'

import { BrandMark } from './BrandMark'
import { Vignette } from './Vignette'

/** Surveyor's notes. `*emphasis*` renders in signal green. */
const NOTES = [
  'Cada zona verde, *medida y vigilada* — no adivinada.',
  'La recomendación la da el modelo; *la decisión, el profesional*.',
  'Del *satélite* y el *sensor de campo* a una sola pantalla.',
  'Riesgo a *48 h* antes de que la hoja lo muestre.',
  'Abrí la app y sabé *cómo amaneció tu cultivo*, en 10 segundos.',
  'Menos recorridas a ciegas; *más decisiones con respaldo*.',
  'Tu experiencia y el modelo, *tirando parejo*.',
]

function renderNote(text: string) {
  return text.split(/(\*[^*]+\*)/).map((part, i) =>
    part.startsWith('*') && part.endsWith('*') ? (
      <b key={i} className="font-semibold text-[#7ee0a6]">
        {part.slice(1, -1)}
      </b>
    ) : (
      <span key={i}>{part}</span>
    ),
  )
}

export function BlueprintPanel({ step }: { step: 1 | 2 | 3 }) {
  const [phase, setPhase] = useState(0)
  const [paused, setPaused] = useState(false)

  useEffect(() => {
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    if (reduce || paused) return
    const id = setInterval(() => setPhase((p) => (p + 1) % NOTES.length), 5200)
    return () => clearInterval(id)
  }, [paused])

  const steps = ['Datos', 'Verificar', 'Listo']

  return (
    <aside
      className="reg relative flex flex-col gap-3 overflow-hidden px-8 py-8 text-white backdrop-blur-[18px] backdrop-saturate-150 max-[900px]:px-6 max-[900px]:py-6"
      style={{
        background:
          'linear-gradient(157deg, rgba(255,255,255,0.18), rgba(255,255,255,0) 42%), rgba(30,58,90,0.82)',
      }}
    >
      {/* blueprint grid */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 opacity-20"
        style={{
          backgroundImage:
            'linear-gradient(rgba(255,255,255,.6) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.6) 1px, transparent 1px)',
          backgroundSize: '26px 26px',
        }}
      />
      <RegMarks />

      <div className="relative flex items-center gap-3">
        <BrandMark className="size-10 flex-none" />
        <div className="leading-tight">
          <div className="text-[13px] font-bold tracking-[0.06em]">BLOOM WATCH RD</div>
          <div className="mt-0.5 text-[10.5px] uppercase tracking-[0.14em] text-white/60">
            Módulo de visibilidad de cultivos
          </div>
        </div>
      </div>

      <div className="relative flex flex-1 flex-col items-center justify-center gap-1">
        <div
          className="bw-vig relative h-[208px] w-full cursor-pointer max-[900px]:hidden"
          onMouseEnter={() => setPaused(true)}
          onMouseLeave={() => setPaused(false)}
          onClick={() => setPhase((p) => (p + 1) % NOTES.length)}
        >
          <Vignette phase={phase} />
        </div>

        <p
          key={phase}
          className="bw-rise relative mx-auto mt-1.5 min-h-[3em] max-w-[31ch] text-center text-[16px] font-medium leading-normal text-white [text-shadow:0_1px_10px_rgba(0,0,0,0.3)] max-[900px]:text-[13px]"
        >
          {renderNote(NOTES[phase])}
        </p>

        <div className="mt-3 flex flex-wrap justify-center gap-[7px]" role="tablist" aria-label="Frase">
          {NOTES.map((_, i) => (
            <button
              key={i}
              type="button"
              aria-label={`Frase ${i + 1}`}
              aria-current={i === phase}
              onClick={() => setPhase(i)}
              className={cn(
                'h-[5px] rounded-[3px] transition-all duration-200',
                'focus-visible:outline focus-visible:outline-2 focus-visible:outline-white',
                i === phase ? 'w-[30px] bg-white' : 'w-[20px] bg-white/30',
              )}
            />
          ))}
        </div>
      </div>

      <ol className="relative flex items-center gap-3 text-[11px]">
        {steps.map((label, i) => {
          const n = i + 1
          const done = n < step
          const active = n === step
          return (
            <li key={label} className="flex items-center gap-2">
              <span
                className={cn(
                  'grid size-5 place-items-center border font-[Fira_Code,monospace] text-[10px] transition-all',
                  done
                    ? 'border-white bg-white text-accent-strong'
                    : active
                      ? 'border-white text-white shadow-[0_0_0_4px_rgba(255,255,255,0.12)]'
                      : 'border-white/35 text-white/45',
                )}
              >
                {done ? '✓' : n}
              </span>
              <span className={active || done ? 'text-white/85' : 'text-white/45'}>{label}</span>
              {i < steps.length - 1 && <span className="ml-1 text-white/25">·</span>}
            </li>
          )
        })}
      </ol>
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
