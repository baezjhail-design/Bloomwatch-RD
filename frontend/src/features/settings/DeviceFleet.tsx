/**
 * Purpose: The registered ESP32 fleet — battery and signal per node, so an
 *          operator sees which node needs a visit without going to the field.
 * Inputs:  DispositivoEstado[].
 * Outputs: A glass panel with a device table.
 */
import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'
import { ago, num } from '@/lib/format'
import type { DispositivoEstado } from '@/lib/types'

const BAT_COLOR: Record<string, string> = { ok: '#1c7a43', baja: '#a35c07', critica: '#b02a1f' }
const SIGNAL_LABEL: Record<string, string> = { buena: 'Buena', media: 'Media', debil: 'Débil' }

interface DeviceFleetProps {
  dispositivos: DispositivoEstado[]
}

export function DeviceFleet({ dispositivos }: DeviceFleetProps) {
  const offline = dispositivos.filter((d) => !d.en_linea).length

  return (
    <Panel
      index="02"
      title={`Dispositivos ESP32 · ${dispositivos.length}`}
      action={
        offline > 0 && (
          <span className="mono text-[11px] font-semibold text-crit">{offline} sin reporte</span>
        )
      }
    >
      <div className="overflow-x-auto">
        <table className="w-full min-w-[620px] border-collapse text-left">
          <thead>
            <tr className="text-[10.5px] uppercase tracking-[0.08em] text-ink-3">
              <th className="border-b border-hair-2 px-2 py-2 font-bold">Nodo</th>
              <th className="border-b border-hair-2 px-2 py-2 font-bold">Zona</th>
              <th className="border-b border-hair-2 px-2 py-2 font-bold">Batería</th>
              <th className="border-b border-hair-2 px-2 py-2 font-bold">Señal</th>
              <th className="border-b border-hair-2 px-2 py-2 font-bold">Últ. reporte</th>
              <th className="border-b border-hair-2 px-2 py-2 font-bold">Estado</th>
            </tr>
          </thead>
          <tbody>
            {dispositivos.map((d) => (
              <tr key={d.device_id} className={cn('border-b border-hair last:border-b-0', !d.en_linea && 'opacity-70')}>
                <td className="mono px-2 py-2 text-[12px] font-bold text-ink">{d.device_id}</td>
                <td className="mono px-2 py-2 text-[12px] text-ink-2">{d.zona_codigo}</td>
                <td className="px-2 py-2">
                  <div className="flex items-center gap-2">
                    <div className="h-2 w-16 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
                      <div
                        className="h-full rounded-[2px]"
                        style={{ width: `${Math.round(d.bateria_pct)}%`, background: BAT_COLOR[d.estado_bateria] }}
                      />
                    </div>
                    <span className="mono text-[11.5px]" style={{ color: BAT_COLOR[d.estado_bateria] }}>
                      {num(d.bateria_pct)}%
                    </span>
                  </div>
                </td>
                <td className="px-2 py-2">
                  <span className="mono text-[11.5px] text-ink-2">
                    {SIGNAL_LABEL[d.calidad_senal]} · {d.rssi} dBm
                  </span>
                </td>
                <td className="mono px-2 py-2 text-[11.5px] text-ink-3">{ago(d.last_seen)}</td>
                <td className="px-2 py-2">
                  <span
                    className={cn(
                      'mono inline-flex items-center gap-1.5 rounded-[3px] px-1.5 py-0.5 text-[10.5px] font-bold uppercase',
                      d.en_linea ? 'bg-ok-tint text-ok' : 'bg-crit-tint text-crit',
                    )}
                  >
                    <span className="size-1.5 rounded-full bg-current" aria-hidden />
                    {d.en_linea ? 'En línea' : 'Sin reporte'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-[11px] text-ink-3">
        Los nodos marcados “demo” son de muestra hasta que el simulador o el
        hardware real empiecen a reportar.
      </p>
    </Panel>
  )
}
