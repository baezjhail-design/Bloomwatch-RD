/**
 * Purpose: Explicit confirmation before a recommendation is approved and sent to
 *          the external irrigation system. The approving professional must type
 *          their name — the backend requires it and it goes into the trace.
 * Inputs:  the recommendation being approved (or null = closed), an onClose
 *          callback, and the approve mutation.
 * Outputs: A modal dialog.
 */
import { useState } from 'react'

import { Button } from '@/components/ui/Button'
import { Dialog } from '@/components/ui/Dialog'
import type { useApproveRecomendacion } from '@/hooks/useRecomendaciones'
import { codigoFromZonaId, type Recomendacion } from '@/lib/types'

interface ApproveDialogProps {
  rec: Recomendacion | null
  onClose: () => void
  onApproved: (zonaId: string) => void
  approve: ReturnType<typeof useApproveRecomendacion>
}

export function ApproveDialog({ rec, onClose, onApproved, approve }: ApproveDialogProps) {
  // Parent remounts this component (key by rec id) each time it opens, so a bare
  // useState is already fresh per recommendation.
  const [nombre, setNombre] = useState('')

  function submit() {
    if (!rec || !nombre.trim()) return
    const zonaId = rec.zona_id
    approve.mutate(
      { recId: rec.id, aprobadoPor: nombre.trim() },
      {
        onSuccess: () => {
          onApproved(zonaId)
          onClose()
        },
      },
    )
  }

  return (
    <Dialog
      open={rec != null}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
      title="Aprobar y enviar al sistema de riego"
      description="Bloom Watch entregará esta sugerencia al sistema de riego externo. La ejecución sigue siendo decisión del sistema y del profesional a cargo; tu aprobación queda registrada con tu nombre."
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={approve.isPending}>
            Cancelar
          </Button>
          <Button
            variant="primary"
            onClick={submit}
            disabled={approve.isPending || !nombre.trim()}
          >
            {approve.isPending ? 'Enviando…' : 'Confirmar y enviar'}
          </Button>
        </>
      }
    >
      {rec && (
        <div className="flex flex-col gap-3">
          <div className="rounded-[7px] border border-hair bg-panel-2 px-3 py-2">
            <p className="mono text-[11.5px] font-bold text-ink">
              Zona {codigoFromZonaId(rec.zona_id)}
            </p>
            <p className="mt-0.5 text-[12.5px] text-ink-2">{rec.accion}</p>
          </div>
          <label className="flex flex-col gap-1">
            <span className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">
              Profesional que aprueba
            </span>
            <input
              autoFocus
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && submit()}
              placeholder="Nombre y cargo"
              className="rounded-[6px] border border-hair-2 bg-panel-solid px-2.5 py-1.5 text-[12.5px] text-ink outline-none focus:border-accent"
            />
          </label>
          {approve.error && (
            <p className="mono text-[11.5px] text-crit" role="alert">
              {approve.error instanceof Error
                ? approve.error.message
                : 'No se pudo aprobar la recomendación.'}
            </p>
          )}
        </div>
      )}
    </Dialog>
  )
}
