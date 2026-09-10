/**
 * Purpose: The fixed strip along the bottom of the satellite map that declares,
 *          in plain words, where the numbers on screen come from and how old
 *          they are. Text is built from the MetaOrigen objects, never hardcoded,
 *          so it always tells the truth: real Sentinel-2 + Open-Meteo, or a
 *          synthetic estimate with no provider connected.
 * Inputs:  the crop-state origin and the climate origin (both MetaOrigen | null).
 * Outputs: a strip element positioned by the parent.
 */
import { formatAntiguedad, type MetaOrigen } from '@/lib/origen'

interface Props {
  origen: MetaOrigen | null
  origenClima: MetaOrigen | null
}

export function SatelliteSourceBar({ origen, origenClima }: Props) {
  const synthetic = !origen || origen.fuente === 'sintetico'

  return (
    <div
      role="status"
      className="mono absolute inset-x-0 bottom-0 z-[500] flex flex-wrap items-center gap-x-2.5 gap-y-1 border-t border-white/55 bg-gradient-to-b from-white/10 to-white/80 px-3.5 py-2 text-[11px] text-ink-2 backdrop-blur-[10px]"
    >
      <span className="inline-flex items-center gap-1.5">
        <span
          className="size-1.5 rounded-full"
          style={{ background: synthetic ? 'var(--color-warn)' : 'var(--color-accent)' }}
        />
        {synthetic
          ? 'Estimación sintética — sin proveedor satelital conectado'
          : `Fuente: ${origen.detalle}${
              origen.capturado_en ? ` · capturado ${formatAntiguedad(origen.capturado_en)}` : ''
            }`}
      </span>

      {origenClima && (
        <>
          <span className="text-ink-4">—</span>
          <span className="inline-flex items-center gap-1.5">
            <span className="size-1.5 rounded-full bg-[#6f97bd]" />
            clima: {origenClima.detalle}
            {origenClima.capturado_en ? `, ${formatAntiguedad(origenClima.capturado_en)}` : ''}
          </span>
        </>
      )}
    </div>
  )
}
