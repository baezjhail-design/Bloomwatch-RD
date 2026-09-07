/**
 * Purpose: Environmental reading for the parcel currently drawn on the map —
 *          area, NDVI, soil moisture, temperature, moon phase, and a
 *          soil-quality estimate. Values are synthetic estimates for the
 *          location until the satellite provider is configured.
 * Inputs:  AmbienteTerreno (or loading/idle).
 * Outputs: A glass panel.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { num } from '@/lib/format'
import type { AmbienteTerreno } from '@/lib/types'

const NIVEL_CLASS: Record<string, string> = {
  buena: 'bg-ok-tint text-ok border-ok-line',
  regular: 'bg-warn-tint text-warn border-warn-line',
  pobre: 'bg-crit-tint text-crit border-crit-line',
}

interface EnvironmentPanelProps {
  ambiente: AmbienteTerreno | undefined
  isLoading: boolean
  error: unknown
  hasPolygon: boolean
}

export function EnvironmentPanel({
  ambiente,
  isLoading,
  error,
  hasPolygon,
}: EnvironmentPanelProps) {
  return (
    <Panel index="02" title="Lectura ambiental del terreno">
      {!hasPolygon ? (
        <p className="text-[12px] text-ink-3">
          Dibujá un polígono en el mapa para leer NDVI, humedad, temperatura, fase
          lunar y calidad de tierra del lugar.
        </p>
      ) : (
        <QueryState isLoading={isLoading} error={error}>
          {ambiente && (
            <div className="flex flex-col gap-3">
              <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
                <Reading label="Superficie" value={`${num(ambiente.hectareas, 2)} ha`} />
                <Reading label="NDVI" value={num(ambiente.ndvi, 2)} />
                <Reading label="Humedad de suelo" value={`${num(ambiente.humedad_suelo_pct)} %`} />
                <Reading label="Temperatura" value={`${num(ambiente.temperatura_c)} °C`} />
              </dl>

              <div className="border-t border-hair pt-2">
                <p className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">Fase lunar</p>
                <p className="mono mt-1 text-[13px] text-ink">
                  {ambiente.fase_lunar.fase}
                  <span className="ml-2 text-[11px] text-ink-3">
                    {num(ambiente.fase_lunar.iluminacion_pct)}% iluminada
                  </span>
                </p>
              </div>

              <div className="border-t border-hair pt-2">
                <p className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">Calidad de tierra</p>
                <div className="mt-1 flex items-center gap-2">
                  <span
                    className={`mono rounded-[4px] border px-2 py-0.5 text-[11px] font-bold uppercase ${
                      NIVEL_CLASS[ambiente.calidad_tierra.nivel]
                    }`}
                  >
                    {ambiente.calidad_tierra.nivel}
                  </span>
                  <span className="mono text-[12px] text-ink-2">
                    índice {num(ambiente.calidad_tierra.indice)}
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-ink-3">{ambiente.calidad_tierra.basis}</p>
              </div>

              {ambiente.sintetico && (
                <p className="rounded-[6px] border border-hair-2 bg-panel-2 px-2.5 py-1.5 text-[11px] text-ink-3">
                  Estimación sintética para la ubicación. Los valores reales
                  llegan con el proveedor satelital configurado.
                </p>
              )}
            </div>
          )}
        </QueryState>
      )}
    </Panel>
  )
}

function Reading({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd className="mono mt-1 text-[15px] font-bold text-ink">{value}</dd>
    </div>
  )
}
