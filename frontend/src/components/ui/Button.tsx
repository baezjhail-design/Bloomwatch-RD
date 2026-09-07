/**
 * Purpose: The app's button, in the instrument style — compact, mono-adjacent,
 *          three intents. Used for actions that submit or confirm.
 * Inputs:  `variant` ('primary' | 'ghost' | 'danger'), plus native button props.
 * Outputs: A <button>.
 */
import type { ButtonHTMLAttributes } from 'react'

import { cn } from '@/lib/cn'

type Variant = 'primary' | 'ghost' | 'danger'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-accent text-white border-accent hover:bg-accent-strong',
  ghost: 'bg-panel-2 text-ink-2 border-hair-2 hover:text-ink',
  danger: 'bg-crit-tint text-crit border-crit-line hover:bg-[#f4d2ce]',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
}

export function Button({ variant = 'ghost', className, ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        'inline-flex items-center justify-center gap-1.5 rounded-[7px] border px-3 py-1.5 text-[12px] font-semibold transition-colors',
        'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-50',
        VARIANTS[variant],
        className,
      )}
      {...props}
    />
  )
}
