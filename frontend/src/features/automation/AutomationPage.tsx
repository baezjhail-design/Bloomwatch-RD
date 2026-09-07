/**
 * Purpose: Automation — the rules that make the engine raise an alert or a
 *          recommendation, and the per-crop thresholds those rules read. Editing
 *          a threshold changes what the whole product treats as normal.
 * Inputs:  useAutomatizacion + the toggle / update / reset mutations.
 * Outputs: The Automation screen.
 */
import { QueryState } from '@/components/ui/QueryState'
import {
  useAutomatizacion,
  useResetUmbrales,
  useToggleRegla,
  useUpdateUmbrales,
} from '@/hooks/useAutomatizacion'

import { RulesList } from './RulesList'
import { ThresholdEditor } from './ThresholdEditor'

export function AutomationPage() {
  const config = useAutomatizacion()
  const toggle = useToggleRegla()
  const update = useUpdateUmbrales()
  const reset = useResetUmbrales()

  return (
    <div className="flex flex-col gap-3.5">
      <QueryState isLoading={config.isLoading} error={config.error}>
        {config.data && (
          <>
            <RulesList reglas={config.data.reglas} toggle={toggle} />
            <ThresholdEditor
              umbrales={config.data.umbrales_por_cultivo}
              isLoading={config.isLoading}
              error={config.error}
              update={update}
              reset={reset}
            />
          </>
        )}
      </QueryState>
    </div>
  )
}
