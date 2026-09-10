/**
 * Purpose: One zone, two questions in one card. Top — the "what": the growth
 *          anomaly the analysis engine flagged. Bottom — the "why": the four
 *          scoring factors with their weights, the flagged ones highlighted.
 *          Merges what used to be two separate cards.
 * Inputs:  the zone code.
 * Outputs: A glass panel with a two-section layout.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { StatusChip } from '@/components/ui/StatusChip'
import { useZonaDetalle } from '@/hooks/useScada'
import { num } from '@/lib/format'

// Mirror of ScoreWeights for the demo predio's crop (tabaco). If the score
// weights are ever exposed per crop, swap this for a fetch.
const FACTORES: { key: string; label: string; peso: number; claves: string[] }[] = [
  { key: 'humedad', label: 'Humedad de suelo', peso: 0.35, claves: ['humedad', 'seca', 'seco', 'riego'] },
  { key: 'ndvi', label: 'Vigor (NDVI)', peso: 0.3, claves: ['ndvi', 'vigor', 'veget'] },
  { key: 'dias_sin_riego', label: 'Días sin riego', peso: 0.2, claves: ['riego', 'días sin', 'dias sin'] },
  { key: 'estres_termico', label: 'Estrés térmico', peso: 0.15, claves: ['térmic', 'termic', 'temperatura', 'calor'] },
]

interface AnomalyExplainerCardProps {
  codigo: string
}

export function AnomalyExplainerCard({ codigo }: AnomalyExplainerCardProps) {
  const q = useZonaDetalle(codigo)
  const d = q.data
  const estado = d?.estado
  const factores = estado?.factores_riesgo ?? []
  const flagged = (claves: string[]) =>
    factores.some((f) => claves.some((c) => f.toLowerCase().includes(c)))

  return (
    <Panel title={`Anomalía y su explicación · Zona ${codigo}`}>
      <QueryState isLoading={q.isLoading} error={q.error} isEmpty={estado == null}>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          {estado && <StatusChip estado={estado.estado} size="sm" />}
          <span className="mono text-[13px] font-bold text-ink">
            score {estado ? num(estado.score_salud) : '—'}
          </span>
          <span className="mono text-[11px] text-ink-3">
            humedad {d?.humedad_suelo_pct != null ? `${num(d.humedad_suelo_pct)}%` : '—'} ·{' '}
            {d?.temperatura_c != null ? `${num(d.temperatura_c)}°C` : '—'} · NDVI{' '}
            {d?.ndvi != null ? num(d.ndvi, 2) : '—'}
          </span>
        </div>

        <div className="mt-2.5">
          {factores.length === 0 ? (
            <p className="text-[12px] text-ink-3">
              Sin anomalías: la zona proyecta dentro de parámetros.
            </p>
          ) : (
            <ul className="flex flex-col gap-1.5">
              {factores.map((f, i) => (
                <li key={i} className="flex gap-2 text-[12px] text-ink-2">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-crit" />
                  {f}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="mt-3.5 border-t border-hair pt-2.5">
          <p className="mono mb-1.5 text-[10px] font-bold uppercase tracking-[0.13em] text-ink-3">
            Por qué · peso de cada factor
          </p>
          <ul className="flex flex-col gap-2.5">
            {FACTORES.map((f) => {
              const on = flagged(f.claves)
              return (
                <li key={f.key} className="flex items-center gap-2">
                  <span
                    className="w-32 shrink-0 text-[11px]"
                    style={{ color: on ? 'var(--crit)' : 'var(--ink-3)', fontWeight: on ? 700 : 400 }}
                  >
                    {f.label}
                  </span>
                  <span className="h-2 flex-1 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
                    <span
                      className="block h-full rounded-[2px]"
                      style={{
                        width: `${f.peso * 100}%`,
                        background: on ? 'var(--crit)' : 'var(--accent)',
                        opacity: on ? 1 : 0.55,
                      }}
                    />
                  </span>
                  <span className="mono w-9 shrink-0 text-right text-[11px] text-ink-3">
                    {num(f.peso * 100)}%
                  </span>
                </li>
              )
            })}
          </ul>
        </div>
      </QueryState>
    </Panel>
  )
}
