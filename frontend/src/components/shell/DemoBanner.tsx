/**
 * Purpose: Dismissible top band that appears whenever the screen is showing demo
 *          data (DEMO_MODE, or a demo/mock provider is active). It keeps a live
 *          demo honest: the numbers are a synthetic Dominican tobacco farm, not
 *          a real client's field.
 * Inputs:  useProviders() (GET /api/providers).
 * Outputs: A banner element, or null when everything on screen is a real feed or
 *          the viewer dismissed it this session.
 */
import { useState } from 'react'
import { X } from 'lucide-react'

import { isDemoData, useProviders } from '@/hooks/useProviders'

const DISMISS_KEY = 'bw.demoBanner.dismissed'

function readDismissed(): boolean {
  try {
    return sessionStorage.getItem(DISMISS_KEY) === '1'
  } catch {
    return false
  }
}

export function DemoBanner() {
  const { data } = useProviders()
  const [dismissed, setDismissed] = useState(readDismissed)

  if (dismissed || !isDemoData(data)) return null

  return (
    <div
      role="status"
      className="flex items-center gap-2 border-b border-warn-line bg-warn-tint px-6 py-1.5 text-[11.5px] text-warn"
    >
      <span aria-hidden className="mono font-bold">
        ◇ DEMO
      </span>
      <span className="min-w-0 flex-1 truncate">
        Datos de demostración — finca sintética "Finca Demo Tabacalera". Conectá un
        proveedor real (Copernicus / sistema de riego) para ver datos de campo.
      </span>
      <button
        type="button"
        aria-label="Ocultar aviso de demostración"
        onClick={() => {
          try {
            sessionStorage.setItem(DISMISS_KEY, '1')
          } catch {
            /* private mode: fine, it just won't persist */
          }
          setDismissed(true)
        }}
        className="shrink-0 rounded-[4px] p-0.5 hover:bg-warn/10"
      >
        <X className="size-3.5" />
      </button>
    </div>
  )
}
