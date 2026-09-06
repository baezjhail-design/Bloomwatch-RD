/**
 * Purpose: Consistent loading / error rendering for a screen or card backed by a
 *          TanStack Query result, so no panel ever shows a blank or a raw error.
 * Inputs:  `isLoading`, `error`, `isEmpty`, and the `children` to show on data.
 * Outputs: A skeleton, an error line, an empty note, or the children.
 */
import type { ReactNode } from 'react'

import { cn } from '@/lib/cn'

interface QueryStateProps {
  isLoading: boolean
  error: unknown
  isEmpty?: boolean
  emptyLabel?: string
  className?: string
  children: ReactNode
}

export function QueryState({
  isLoading,
  error,
  isEmpty = false,
  emptyLabel = 'Sin datos para el período.',
  className,
  children,
}: QueryStateProps) {
  if (isLoading) {
    return (
      <div className={cn('flex flex-col gap-2 py-1', className)} aria-busy>
        {[0, 1, 2].map((i) => (
          <div
            key={i}
            className="h-3.5 animate-pulse rounded-[4px] bg-panel-2"
            style={{ width: `${90 - i * 18}%` }}
          />
        ))}
      </div>
    )
  }

  if (error) {
    const message =
      error instanceof Error ? error.message : 'No se pudo cargar la información.'
    return (
      <p className={cn('mono text-[12px] text-crit', className)} role="alert">
        {message}
      </p>
    )
  }

  if (isEmpty) {
    return <p className={cn('text-[12px] text-ink-3', className)}>{emptyLabel}</p>
  }

  return <>{children}</>
}
