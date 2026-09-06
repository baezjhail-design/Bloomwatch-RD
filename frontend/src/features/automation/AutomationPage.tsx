/**
 * Purpose: Automation — the rules that raise an alert or an automatic
 *          recommendation, with editable thresholds per crop. Built in a later
 *          iteration.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function AutomationPage() {
  return (
    <ScreenStub
      title="Automatización"
      summary="Qué condiciones disparan una alerta o una recomendación automática, y con qué umbrales según el cultivo."
      modules={[
        'Lista de reglas: condición → alerta o recomendación',
        'Umbrales editables por cultivo (humedad, NDVI, días sin riego, estrés térmico)',
        'Activar / desactivar cada regla',
      ]}
    />
  )
}
