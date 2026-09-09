/**
 * Purpose: The app's button, in the instrument style — compact, mono-adjacent,
 *          three intents. Used for actions that submit or confirm. A quiet
 *          press-scale everywhere; key call-to-actions opt into a hover lift and
 *          a click ripple via `ripple`.
 * Inputs:  `variant` ('primary' | 'ghost' | 'danger'), `ripple`, plus native
 *          button props.
 * Outputs: A <button>.
 */
import type { ButtonHTMLAttributes, MouseEvent } from 'react'

import { cn } from '@/lib/cn'

type Variant = 'primary' | 'ghost' | 'danger'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-accent text-white border-accent hover:bg-accent-strong',
  ghost: 'bg-panel-2 text-ink-2 border-hair-2 hover:text-ink',
  danger: 'bg-crit-tint text-crit border-crit-line hover:bg-[#f4d2ce]',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  /** Opt-in: hover lift + shadow and a click ripple, for key call-to-actions. */
  ripple?: boolean
}

export function Button({ variant = 'ghost', className, ripple = false, onClick, ...props }: ButtonProps) {
  function handleClick(e: MouseEvent<HTMLButtonElement>) {
    if (ripple && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      const btn = e.currentTarget
      const r = btn.getBoundingClientRect()
      const dot = document.createElement('span')
      dot.className = 'bw-ripple'
      dot.style.left = `${e.clientX - r.left}px`
      dot.style.top = `${e.clientY - r.top}px`
      btn.appendChild(dot)
      window.setTimeout(() => dot.remove(), 600)
    }
    onClick?.(e)
  }

  return (
    <button
      onClick={handleClick}
      className={cn(
        'inline-flex items-center justify-center gap-1.5 rounded-[7px] border px-3 py-1.5 text-[12px] font-semibold',
        'transition-[transform,box-shadow,background-color,color] duration-150 ease-[var(--ease)] active:scale-[0.98]',
        'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-50',
        ripple &&
          'relative overflow-hidden hover:-translate-y-px active:translate-y-0 disabled:hover:translate-y-0 hover:shadow-[0_10px_24px_-9px_rgba(36,72,106,0.55)]',
        VARIANTS[variant],
        className,
      )}
      {...props}
    />
  )
}
