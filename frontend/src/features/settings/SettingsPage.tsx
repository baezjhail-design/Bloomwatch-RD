/**
 * Purpose: Configuration — predios and zones, registered ESP32 devices with
 *          battery/signal, and the data-provider selection. Built in a later
 *          iteration.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function SettingsPage() {
  return (
    <ScreenStub
      title="Configuración"
      summary="Gestión del predio y su instrumentación, y de dónde vienen los datos."
      modules={[
        'Gestión de predios y zonas',
        'Dispositivos ESP32 registrados con estado de batería y señal',
        'Selección de proveedor de datos (demo, NASA POWER, Sentinel Hub, HTTP operativo)',
      ]}
    />
  )
}
