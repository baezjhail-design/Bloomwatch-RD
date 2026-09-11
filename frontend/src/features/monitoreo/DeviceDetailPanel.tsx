/**
 * Purpose: The raw telemetry deep-dive for one selected ESP32 — exactly what
 *          the device itself reported (humidity, temperature, battery, signal)
 *          plus the local thresholds it is applying between polls, so an
 *          operator can tell "device says the soil is dry" from "device
 *          thinks it should warn about it" without guessing at its firmware
 *          config.
 * Inputs:  DispositivoDetalle query result.
 * Outputs: A glass panel: identity header + raw stats + applied thresholds.
 */
import type { ReactNode } from 'react'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { cn } from '@/lib/cn'
import { ago, dateTime, num } from '@/lib/format'
import type { DispositivoDetalle } from '@/lib/types'

const SENAL_LABEL: Record<string, string> = {
  buena: 'Buena',
  media: 'Media',
  debil: 'Débil',
}

interface DeviceDetailPanelProps {
  detalle: DispositivoDetalle | undefined
  isLoading: boolean
  error: unknown
}

export function DeviceDetailPanel({ detalle, isLoading, error }: DeviceDetailPanelProps) {
  return (
    <Panel
      title="Telemetría del dispositivo"
      action={
        detalle && (
          <span
            className={cn(
              'mono inline-flex items-center gap-1.5 text-[11px] font-bold',
              detalle.estado.en_linea ? 'text-ok' : 'text-crit',
            )}
          >
            <span
              aria-hidden
              className={cn('h-1.5 w-1.5 rounded-full', detalle.estado.en_linea ? 'bg-ok' : 'bg-crit')}
            />
            {detalle.estado.en_linea ? 'En línea' : 'Sin reportar'}
          </span>
        )
      }
    >
      <QueryState isLoading={isLoading} error={error}>
        {detalle && (
          <div className="flex flex-col gap-4">
            <div>
              <h4 className="text-[15px] font-bold text-ink">{detalle.nombre}</h4>
              <p className="mono text-[11px] text-ink-3">
                {detalle.device_id} · señal {SENAL_LABEL[detalle.estado.calidad_senal]} (
                {detalle.estado.rssi} dBm) · última transmisión {ago(detalle.estado.last_seen)}
              </p>
            </div>

            <dl className="grid grid-cols-2 gap-x-4 gap-y-3 sm:grid-cols-4">
              <Stat
                label="Humedad de suelo"
                value={
                  detalle.ultima_lectura_sensor
                    ? `${num(detalle.ultima_lectura_sensor.humedad_suelo_pct, 1)}%`
                    : '—'
                }
                warn={
                  detalle.ultima_lectura_sensor != null &&
                  detalle.ultima_lectura_sensor.humedad_suelo_pct <
                    detalle.config.local_thresholds.humedad_suelo_pct_min
                }
              />
              <Stat
                label="Temperatura"
                value={
                  detalle.ultima_lectura_sensor
                    ? `${num(detalle.ultima_lectura_sensor.temperatura_c, 1)}°C`
                    : '—'
                }
                warn={
                  detalle.ultima_lectura_sensor != null &&
                  detalle.ultima_lectura_sensor.temperatura_c >
                    detalle.config.local_thresholds.temperatura_c_max
                }
              />
              <Stat
                label="Batería"
                value={`${num(detalle.estado.bateria_pct, 0)}%`}
                warn={detalle.estado.bateria_pct < detalle.config.local_thresholds.bateria_pct_low}
              />
              <Stat label="RSSI" value={`${detalle.estado.rssi} dBm`} />
            </dl>

            <div className="border-t border-hair pt-3">
              <h5 className="mb-2 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
                Configuración aplicada
              </h5>
              <div className="flex flex-wrap items-center gap-1.5">
                <Chip>cada {Math.round(detalle.config.sampling_interval_seconds / 60)} min</Chip>
                {detalle.config.low_power_mode && <Chip warn>modo bajo consumo</Chip>}
                <Chip>humedad mín. {num(detalle.config.local_thresholds.humedad_suelo_pct_min, 0)}%</Chip>
                <Chip>temp. máx. {num(detalle.config.local_thresholds.temperatura_c_max, 0)}°C</Chip>
                <Chip>batería baja ≤ {num(detalle.config.local_thresholds.bateria_pct_low, 0)}%</Chip>
              </div>
            </div>

            <p className="mono text-[10.5px] text-ink-4">
              generado {dateTime(detalle.generado_en)}
            </p>
          </div>
        )}
      </QueryState>
    </Panel>
  )
}

function Stat({ label, value, warn = false }: { label: string; value: string; warn?: boolean }) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd
        className={cn(
          'mono mt-1 text-[19px] font-bold leading-none',
          warn ? 'text-crit' : 'text-ink',
        )}
      >
        {value}
      </dd>
    </div>
  )
}

function Chip({ children, warn = false }: { children: ReactNode; warn?: boolean }) {
  return (
    <span
      className={cn(
        'mono inline-flex items-center rounded-[4px] border px-1.5 py-0.5 text-[10.5px]',
        warn ? 'border-warn-line bg-warn-tint text-warn' : 'border-hair bg-panel-2 text-ink-2',
      )}
    >
      {children}
    </span>
  )
}
