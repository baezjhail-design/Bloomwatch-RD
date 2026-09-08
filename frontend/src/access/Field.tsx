/**
 * Purpose: One labelled input for the access forms, in the app's instrument
 *          style (hairline border, compact, accent focus ring). Also a <select>
 *          variant and a shared error line. Label and control are associated by
 *          id/htmlFor so the accessible name is exactly the label text.
 * Inputs:  label, plus native input/select props; `hint` for helper text.
 * Outputs: A field group.
 */
import { useId } from 'react'
import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from 'react'

import { cn } from '@/lib/cn'

const CONTROL =
  'w-full rounded-[7px] border border-hair-2 bg-panel-solid px-2.5 py-2 text-[13px] text-ink outline-none transition-colors focus:border-accent'

const LABEL = 'text-[11px] font-semibold uppercase tracking-[0.08em] text-ink-3'

export function Field({
  label,
  hint,
  className,
  children,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: ReactNode }) {
  const id = useId()
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className={LABEL}>
        {label}
      </label>
      <input id={id} className={cn(CONTROL, className)} {...props} />
      {hint && <span className="text-[11px] text-ink-3">{hint}</span>}
      {children}
    </div>
  )
}

export function SelectField({
  label,
  className,
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & { label: string }) {
  const id = useId()
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className={LABEL}>
        {label}
      </label>
      <select id={id} className={cn(CONTROL, 'appearance-none', className)} {...props}>
        {children}
      </select>
    </div>
  )
}

export function FormError({ children }: { children: ReactNode }) {
  if (!children) return null
  return (
    <p
      role="alert"
      className="rounded-[7px] border border-crit-line bg-crit-tint px-2.5 py-2 text-[12px] text-crit"
    >
      {children}
    </p>
  )
}
