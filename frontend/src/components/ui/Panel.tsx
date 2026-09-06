/**
 * Purpose: The core surface primitive — a frosted-glass panel with engineering
 *          corner registration marks and an optional instrument-style header
 *          (mono index, uppercase title, hairline rule, right-aligned slot).
 * Inputs:  `index` (e.g. "01"), `title`, optional `action` node, `className`,
 *          children.
 * Outputs: A <section> element.
 */
import type { ReactNode } from 'react'

import { cn } from '@/lib/cn'

interface PanelProps {
  title?: string
  index?: string
  action?: ReactNode
  className?: string
  bodyClassName?: string
  children: ReactNode
}

export function Panel({
  title,
  index,
  action,
  className,
  bodyClassName,
  children,
}: PanelProps) {
  return (
    <section
      className={cn(
        'glass reg relative flex min-w-0 flex-col rounded-[10px] px-4 pb-4 pt-[15px]',
        className,
      )}
    >
      {title && (
        <div className="mb-3 flex items-baseline gap-2">
          {index && (
            <span className="mono text-[11px] font-semibold text-accent">{index}</span>
          )}
          <h3 className="text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
            {title}
          </h3>
          <span className="h-px flex-1 self-center bg-hair" />
          {action}
        </div>
      )}
      <div className={cn('flex min-w-0 flex-1 flex-col', bodyClassName)}>{children}</div>
    </section>
  )
}
