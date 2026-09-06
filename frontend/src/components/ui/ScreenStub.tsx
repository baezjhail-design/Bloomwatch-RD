/**
 * Purpose: Interim state for a screen whose build is still queued in this phase.
 *          It is deliberately not fake data: it names the screen and lists the
 *          modules it will carry, so navigating there reads as a roadmap, not a
 *          broken page. Each stub is replaced by the real screen, one per
 *          iteration; none ship in the final phase.
 * Inputs:  `title`, `summary`, `modules` (planned contents).
 * Outputs: A glass panel with the plan.
 */
import { Hammer } from 'lucide-react'

import { Panel } from './Panel'

interface ScreenStubProps {
  title: string
  summary: string
  modules: string[]
}

export function ScreenStub({ title, summary, modules }: ScreenStubProps) {
  return (
    <div className="mx-auto max-w-3xl">
      <Panel index="—" title={title}>
        <div className="flex items-start gap-3">
          <div className="mt-0.5 grid size-9 shrink-0 place-items-center rounded-[7px] border border-hair-2 bg-panel-2 text-ink-3">
            <Hammer className="size-4" strokeWidth={2} />
          </div>
          <div>
            <p className="text-[13px] text-ink-2">{summary}</p>
            <p className="mt-1 text-[11.5px] text-ink-3">
              Pantalla en construcción en esta fase. Contenido previsto:
            </p>
            <ul className="mt-2 flex flex-col gap-1.5">
              {modules.map((m) => (
                <li key={m} className="flex gap-2 text-[12.5px] text-ink-2">
                  <span className="mono mt-px text-accent" aria-hidden>
                    ·
                  </span>
                  {m}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </Panel>
    </div>
  )
}
