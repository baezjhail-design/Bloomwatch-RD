/**
 * Purpose: Prediction & irrigation — moisture forecast, 48 h critical-risk
 *          ranking and the external irrigation calendar. Built in a later
 *          iteration.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function PredictionPage() {
  return (
    <ScreenStub
      title="Predicción & riego"
      summary="Qué se espera en las próximas horas y qué zonas vigilar, junto al calendario de riego del sistema externo."
      modules={[
        'Forecast de humedad a 6 / 12 / 24 h con banda de intervalo de confianza',
        'Ranking de zonas por probabilidad de entrar en estado crítico a 48 h',
        'Calendario de riego programado por el sistema externo',
      ]}
    />
  )
}
