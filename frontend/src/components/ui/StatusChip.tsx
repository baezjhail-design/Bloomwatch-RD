/**
 * Purpose: Zone-status pill. Field staff read these at a glance, so status is
 *          carried by colour AND a distinct shape glyph AND the word — never
 *          colour alone (see PRODUCT.md accessibility note).
 * Inputs:  `estado` ("optimo" | "atencion" | "critico"), optional `size`.
 * Outputs: An inline chip element.
 */
import { cn } from '@/lib/cn'

export type Estado = 'optimo' | 'atencion' | 'critico'

const MAP: Record<Estado, { label: string; glyph: string; className: string }> = {
  optimo: {
    label: 'Óptimo',
    glyph: '●',
    className: 'bg-ok-tint text-ok border-ok-line',
  },
  atencion: {
    label: 'Atención',
    glyph: '▲',
    className: 'bg-warn-tint text-warn border-warn-line',
  },
  critico: {
    label: 'Crítico',
    glyph: '■',
    className: 'bg-crit-tint text-crit border-crit-line',
  },
}

interface StatusChipProps {
  estado: Estado
  size?: 'sm' | 'md'
  className?: string
}

export function StatusChip({ estado, size = 'md', className }: StatusChipProps) {
  const cfg = MAP[estado]
  return (
    <span
      className={cn(
        'mono inline-flex items-center gap-1.5 rounded-[4px] border font-bold uppercase tracking-[0.04em]',
        size === 'sm' ? 'px-1.5 py-0.5 text-[11px]' : 'px-2 py-1 text-[11px]',
        cfg.className,
        className,
      )}
    >
      <span aria-hidden>{cfg.glyph}</span>
      {cfg.label}
    </span>
  )
}
