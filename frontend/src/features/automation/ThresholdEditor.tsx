/**
 * Purpose: Edit one crop's thresholds. These values feed the whole analysis
 *          engine, so a save re-scores every zone. Local edits are staged and
 *          only the changed fields are sent.
 * Inputs:  the UmbralesCultivo list; the update + reset mutations.
 * Outputs: A glass panel with a crop selector and a field grid.
 */
import { useMemo, useState } from 'react'

import { Button } from '@/components/ui/Button'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import type { useResetUmbrales, useUpdateUmbrales } from '@/hooks/useAutomatizacion'
import { cn } from '@/lib/cn'
import type { UmbralesCultivo } from '@/lib/types'

type Field = Exclude<keyof UmbralesCultivo, 'cultivo' | 'modificado'>

const FIELDS: { key: Field; label: string; step: number }[] = [
  { key: 'humedad_optima_min_pct', label: 'Humedad óptima mín. (%)', step: 1 },
  { key: 'humedad_optima_max_pct', label: 'Humedad óptima máx. (%)', step: 1 },
  { key: 'tolerancia_humedad_pct', label: 'Tolerancia de humedad (pts)', step: 1 },
  { key: 'umbral_termico_c', label: 'Umbral térmico (°C)', step: 0.5 },
  { key: 'rango_estres_termico_c', label: 'Rango de estrés térmico (°C)', step: 0.5 },
  { key: 'ndvi_minimo', label: 'NDVI mínimo', step: 0.01 },
  { key: 'ndvi_saludable', label: 'NDVI saludable', step: 0.01 },
  { key: 'dias_sin_riego_criticos', label: 'Días sin riego críticos', step: 1 },
]

interface ThresholdEditorProps {
  umbrales: UmbralesCultivo[]
  isLoading: boolean
  error: unknown
  update: ReturnType<typeof useUpdateUmbrales>
  reset: ReturnType<typeof useResetUmbrales>
}

export function ThresholdEditor({
  umbrales,
  isLoading,
  error,
  update,
  reset,
}: ThresholdEditorProps) {
  const [cultivo, setCultivo] = useState<string | null>(null)
  const [draft, setDraft] = useState<Partial<Record<Field, string>>>({})

  const active = umbrales.find((u) => u.cultivo === (cultivo ?? umbrales[0]?.cultivo))

  const changed = useMemo(() => {
    if (!active) return {}
    const out: Record<string, number> = {}
    for (const { key } of FIELDS) {
      const raw = draft[key]
      if (raw === undefined || raw === '') continue
      const n = Number(raw)
      if (!Number.isNaN(n) && n !== active[key]) out[key] = n
    }
    return out
  }, [draft, active])

  function selectCultivo(next: string) {
    setCultivo(next)
    setDraft({})
  }

  function save() {
    if (!active || Object.keys(changed).length === 0) return
    update.mutate(
      { cultivo: active.cultivo, patch: changed },
      { onSuccess: () => setDraft({}) },
    )
  }

  return (
    <Panel
      index="02"
      title="Umbrales por cultivo"
      action={
        active?.modificado && (
          <span className="mono text-[10.5px] uppercase text-warn">modificado</span>
        )
      }
    >
      <QueryState isLoading={isLoading} error={error} isEmpty={umbrales.length === 0}>
        {active && (
          <>
            <div className="mb-3 flex flex-wrap gap-1.5">
              {umbrales.map((u) => (
                <button
                  key={u.cultivo}
                  type="button"
                  onClick={() => selectCultivo(u.cultivo)}
                  className={cn(
                    'rounded-full border px-3 py-1 text-[11.5px] font-semibold capitalize transition-colors',
                    u.cultivo === active.cultivo
                      ? 'border-accent bg-accent text-white'
                      : 'border-hair-2 bg-panel-2 text-ink-3 hover:text-ink',
                  )}
                >
                  {u.cultivo}
                  {u.modificado && u.cultivo !== active.cultivo && ' *'}
                </button>
              ))}
            </div>

            <div className="grid gap-x-4 gap-y-3 sm:grid-cols-2">
              {FIELDS.map(({ key, label, step }) => {
                const value = draft[key] ?? String(active[key])
                const isDirty = key in changed
                return (
                  <label key={key} className="flex flex-col gap-1">
                    <span className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">
                      {label}
                    </span>
                    <input
                      type="number"
                      step={step}
                      value={value}
                      onChange={(e) => setDraft((d) => ({ ...d, [key]: e.target.value }))}
                      className={cn(
                        'mono rounded-[6px] border bg-panel-solid px-2.5 py-1.5 text-[12.5px] text-ink outline-none focus:border-accent',
                        isDirty ? 'border-accent' : 'border-hair-2',
                      )}
                    />
                  </label>
                )
              })}
            </div>

            {update.error && (
              <p className="mono mt-3 text-[11.5px] text-crit" role="alert">
                {update.error instanceof Error ? update.error.message : 'No se pudo guardar.'}
              </p>
            )}

            <div className="mt-4 flex flex-wrap items-center gap-2">
              <Button
                variant="primary"
                onClick={save}
                disabled={update.isPending || Object.keys(changed).length === 0}
              >
                {update.isPending
                  ? 'Guardando…'
                  : `Guardar ${Object.keys(changed).length || ''} cambio${
                      Object.keys(changed).length === 1 ? '' : 's'
                    }`}
              </Button>
              <Button
                variant="ghost"
                onClick={() => reset.mutate(active.cultivo, { onSuccess: () => setDraft({}) })}
                disabled={reset.isPending || !active.modificado}
              >
                Restablecer valores base
              </Button>
            </div>
            <p className="mt-2 text-[11px] text-ink-3">
              Guardar re-evalúa el estado de todas las zonas de ese cultivo.
            </p>
          </>
        )}
      </QueryState>
    </Panel>
  )
}
