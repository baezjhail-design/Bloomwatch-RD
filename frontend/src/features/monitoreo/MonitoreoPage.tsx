/**
 * Purpose: Monitoreo de cultivos — the per-device ESP32 deep-dive. A compact
 *          fleet strip picks the device ("Sistema de riego {zona}"); below it,
 *          its raw telemetry, its zone's recent history and its crop context
 *          (health, NDVI, active recommendation) sit side by side, so a
 *          reading is never read without the agronomic story around it.
 * Inputs:  none (reads the demo predio's device fleet).
 * Outputs: The Monitoreo screen.
 */
import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'

import { useDispositivoDetalle, useFlotaDispositivos } from '@/hooks/useMonitoreo'

import { CropContextCard } from './CropContextCard'
import { DeviceDetailPanel } from './DeviceDetailPanel'
import { DeviceHistoryChart } from './DeviceHistoryChart'
import { FleetStatusStrip } from './FleetStatusStrip'

const container = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.06 } },
}

const item = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.32, ease: [0.22, 0.61, 0.36, 1] as const } },
}

export function MonitoreoPage() {
  const [deviceId, setDeviceId] = useState<string | null>(null)
  const navigate = useNavigate()

  const flota = useFlotaDispositivos()
  const detalle = useDispositivoDetalle(deviceId)
  const dispositivos = flota.data?.dispositivos ?? []

  // Default to the first device (worst-first, per device_status_list's own
  // ordering) once the fleet loads; never override an operator's own pick.
  useEffect(() => {
    if (deviceId == null && dispositivos.length > 0) setDeviceId(dispositivos[0].device_id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dispositivos.length])

  return (
    <div className="flex flex-col gap-3.5">
      <FleetStatusStrip
        dispositivos={dispositivos}
        isLoading={flota.isLoading}
        error={flota.error}
        selected={deviceId}
        onSelect={setDeviceId}
      />

      <motion.div
        variants={container}
        initial="hidden"
        animate="visible"
        className="grid items-start gap-3.5 lg:grid-cols-12"
      >
        <motion.div variants={item} className="lg:col-span-5">
          <DeviceDetailPanel detalle={detalle.data} isLoading={detalle.isLoading} error={detalle.error} />
        </motion.div>

        <motion.div variants={item} className="lg:col-span-7">
          <DeviceHistoryChart
            historial={detalle.data?.historial ?? []}
            isLoading={detalle.isLoading}
            error={detalle.error}
          />
        </motion.div>

        <motion.div variants={item} className="lg:col-span-12">
          <CropContextCard
            contexto={detalle.data?.contexto_cultivo}
            recomendacionActivaId={detalle.data?.recomendacion_activa_id}
            isLoading={detalle.isLoading}
            error={detalle.error}
            onVerRecomendacion={() => navigate('/recomendaciones')}
          />
        </motion.div>
      </motion.div>
    </div>
  )
}
