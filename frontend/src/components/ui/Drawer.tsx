/**
 * Purpose: Accessible right-side sheet (Radix), built on the same primitive as
 *          `Dialog` — focus trap, Escape, and aria wiring come from Radix — but
 *          anchored to the right edge as a slide-in panel instead of a centered
 *          modal. Used by the Riesgos screen's zone detail drawer.
 * Inputs:  `open`, `onOpenChange`, `title`, `description`, children (body).
 * Outputs: A portalled, right-anchored sheet.
 */
import * as RD from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { ReactNode } from 'react'

interface DrawerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description?: string
  children?: ReactNode
}

export function Drawer({ open, onOpenChange, title, description, children }: DrawerProps) {
  return (
    <RD.Root open={open} onOpenChange={onOpenChange}>
      <RD.Portal>
        <RD.Overlay className="fixed inset-0 z-40 bg-[rgba(20,34,48,0.42)] backdrop-blur-[2px] data-[state=open]:animate-[rise_0.15s_ease]" />
        <RD.Content className="glass fixed right-0 top-0 z-50 h-full w-[min(560px,94vw)] overflow-y-auto border-l border-r-0 border-t-0 border-b-0 shadow-[var(--shadow-pop)] data-[state=open]:animate-[slide-in-right_0.22s_var(--ease)]">
          <div className="flex items-start justify-between gap-4 border-b border-hair p-5">
            <div>
              <RD.Title className="text-[14px] font-semibold text-ink">{title}</RD.Title>
              {description && (
                <RD.Description className="mt-1 text-[12.5px] text-ink-2">
                  {description}
                </RD.Description>
              )}
            </div>
            <RD.Close
              className="rounded-[5px] p-1 text-ink-3 transition-colors hover:text-ink"
              aria-label="Cerrar"
            >
              <X className="size-4" strokeWidth={2} />
            </RD.Close>
          </div>
          {children && <div className="p-5">{children}</div>}
        </RD.Content>
      </RD.Portal>
    </RD.Root>
  )
}
