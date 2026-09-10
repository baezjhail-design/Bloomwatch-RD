/**
 * Purpose: Small chip that states where a value came from. Field and business
 *          readers must be able to tell a real measurement from a synthetic
 *          estimate at a glance -- carried by glyph AND word AND colour, never
 *          colour alone (PRODUCT.md accessibility note).
 * Inputs:  `origen` (MetaOrigen), optional `withAge` to append "· hace 3 d".
 * Outputs: An inline chip element.
 */
import { cn } from '@/lib/cn'
import { ORIGEN_META, formatAntiguedad, type MetaOrigen } from '@/lib/origen'

interface OriginTagProps {
  origen: MetaOrigen
  withAge?: boolean
  title?: string
  className?: string
}

export function OriginTag({ origen, withAge = true, title, className }: OriginTagProps) {
  const meta = ORIGEN_META[origen.fuente]
  const age = withAge ? formatAntiguedad(origen.capturado_en) : null
  return (
    <span
      title={title ?? origen.detalle}
      className={cn(
        'mono inline-flex items-center gap-1 rounded-[4px] border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.04em]',
        origen.fuente === 'sintetico' && 'border-dashed',
        meta.className,
        className,
      )}
    >
      <span aria-hidden>{meta.glyph}</span>
      {meta.label}
      {age && age !== '—' && <span className="font-normal opacity-80">· {age}</span>}
    </span>
  )
}
