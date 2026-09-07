/**
 * Purpose: Configuration — the predio and its zones, the ESP32 device fleet with
 *          battery and signal, and the data-provider selection.
 * Inputs:  useConfiguracion + the set-provider mutation.
 * Outputs: The Configuration screen.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useConfiguracion, useSetProvider } from '@/hooks/useConfiguracion'
import { dateShort, num } from '@/lib/format'

import { DeviceFleet } from './DeviceFleet'
import { ProviderSelector } from './ProviderSelector'

export function SettingsPage() {
  const config = useConfiguracion()
  const setProvider = useSetProvider()
  const d = config.data

  return (
    <div className="flex flex-col gap-3.5">
      <QueryState isLoading={config.isLoading} error={config.error}>
        {d && (
          <>
            <Panel index="01" title="Predio y zonas">
              <dl className="grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-4">
                <Field label="Predio" value={d.predio.nombre} />
                <Field label="Cultivo" value={d.predio.cultivo} className="capitalize" />
                <Field label="Superficie" value={`${num(d.predio.superficie_ha, 1)} ha`} />
                <Field label="Zonas" value={String(d.predio.zonas.length)} />
                <Field label="Siembra" value={dateShort(d.predio.fecha_siembra)} />
                <Field
                  label="Ubicación"
                  value={`${d.predio.lat.toFixed(4)}, ${d.predio.lon.toFixed(4)}`}
                />
              </dl>

              <div className="mt-4 flex flex-wrap gap-1.5 border-t border-hair pt-3">
                {[...d.predio.zonas]
                  .sort((a, b) => a.codigo.localeCompare(b.codigo))
                  .map((z) => (
                    <span
                      key={z.codigo}
                      className="mono rounded-[5px] border border-hair-2 bg-panel-2 px-2 py-1 text-[11px] text-ink-2"
                      title={`${num(z.superficie_ha, 1)} ha`}
                    >
                      {z.codigo}
                    </span>
                  ))}
              </div>
              <p className="mt-2 text-[11px] text-ink-3">
                {d.demo_mode
                  ? 'Modo demo: el predio y sus zonas son de muestra. La edición y el alta de nuevos predios llegan con la base de datos.'
                  : 'La edición de predios y zonas se hace desde este panel.'}
              </p>
            </Panel>

            <DeviceFleet dispositivos={d.dispositivos} />
            <ProviderSelector providers={d.providers} setProvider={setProvider} />
          </>
        )}
      </QueryState>
    </div>
  )
}

function Field({
  label,
  value,
  className,
}: {
  label: string
  value: string
  className?: string
}) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd className={`mono mt-1 text-[13px] font-bold text-ink ${className ?? ''}`}>{value}</dd>
    </div>
  )
}
