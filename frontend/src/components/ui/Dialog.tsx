/**
 * Purpose: Accessible modal dialog (Radix) styled to the glass system, used for
 *          explicit confirmations such as approving a recommendation. Radix
 *          handles focus trap, Escape, and aria wiring.
 * Inputs:  `open`, `onOpenChange`, `title`, `description`, children (body), and
 *          `footer` (action row).
 * Outputs: A portalled dialog.
 */
import * as RD from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { ReactNode } from 'react'

interface DialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description?: string
  children?: ReactNode
  footer?: ReactNode
}

export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
}: DialogProps) {
  return (
    <RD.Root open={open} onOpenChange={onOpenChange}>
      <RD.Portal>
        <RD.Overlay className="fixed inset-0 z-40 bg-[rgba(20,34,48,0.42)] backdrop-blur-[2px] data-[state=open]:animate-[rise_0.15s_ease]" />
        <RD.Content className="glass reg fixed left-1/2 top-1/2 z-50 w-[min(440px,92vw)] -translate-x-1/2 -translate-y-1/2 rounded-[10px] p-5 shadow-[var(--shadow-pop)] data-[state=open]:animate-[rise_0.18s_ease]">
          <div className="mb-1 flex items-start justify-between gap-4">
            <RD.Title className="text-[14px] font-semibold text-ink">{title}</RD.Title>
            <RD.Close
              className="rounded-[5px] p-1 text-ink-3 transition-colors hover:text-ink"
              aria-label="Cerrar"
            >
              <X className="size-4" strokeWidth={2} />
            </RD.Close>
          </div>
          {description && (
            <RD.Description className="text-[12.5px] text-ink-2">{description}</RD.Description>
          )}
          {children && <div className="mt-3">{children}</div>}
          {footer && <div className="mt-5 flex justify-end gap-2">{footer}</div>}
        </RD.Content>
      </RD.Portal>
    </RD.Root>
  )
}
