/**
 * Purpose: Choose the data provider for each feed. Only a configured provider is
 *          selectable; the real ones need credentials in the .env, so in a demo
 *          the choice cannot break inference.
 * Inputs:  ProviderOpcion[]; the set-provider mutation.
 * Outputs: A glass panel with two feed groups.
 */
import { Panel } from '@/components/ui/Panel'
import type { useSetProvider } from '@/hooks/useConfiguracion'
import { cn } from '@/lib/cn'
import type { ProviderOpcion } from '@/lib/types'

const FEED_LABEL: Record<string, string> = {
  remote: 'Observación de cultivo (satélite / clima)',
  operational: 'Sistema de riego (feed operativo)',
}

interface ProviderSelectorProps {
  providers: ProviderOpcion[]
  setProvider: ReturnType<typeof useSetProvider>
}

export function ProviderSelector({ providers, setProvider }: ProviderSelectorProps) {
  const feeds: Array<'remote' | 'operational'> = ['remote', 'operational']

  return (
    <Panel index="03" title="Proveedor de datos">
      <div className="flex flex-col gap-4">
        {feeds.map((feed) => (
          <div key={feed}>
            <p className="text-[11px] font-bold uppercase tracking-[0.1em] text-ink-3">
              {FEED_LABEL[feed]}
            </p>
            <div className="mt-2 flex flex-col gap-1.5">
              {providers
                .filter((p) => p.feed === feed)
                .map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    disabled={!p.configurado || p.activo || setProvider.isPending}
                    onClick={() => setProvider.mutate({ feed, providerId: p.id })}
                    className={cn(
                      'flex items-center gap-3 rounded-[7px] border px-3 py-2 text-left transition-colors',
                      p.activo
                        ? 'border-accent bg-accent-soft'
                        : p.configurado
                          ? 'border-hair-2 bg-panel-2 hover:border-accent'
                          : 'border-hair bg-panel-2 opacity-60',
                    )}
                  >
                    <span
                      className={cn(
                        'grid size-4 shrink-0 place-items-center rounded-full border-2',
                        p.activo ? 'border-accent' : 'border-hair-2',
                      )}
                    >
                      {p.activo && <span className="size-2 rounded-full bg-accent" />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="text-[12.5px] font-semibold text-ink">{p.nombre}</span>
                      <span className="mono ml-2 text-[10.5px] text-ink-3">{p.id}</span>
                    </span>
                    {p.activo ? (
                      <span className="mono text-[10.5px] font-bold uppercase text-accent">Activo</span>
                    ) : !p.configurado ? (
                      <span className="mono text-[10.5px] uppercase text-ink-3">
                        requiere credenciales
                      </span>
                    ) : null}
                  </button>
                ))}
            </div>
          </div>
        ))}
        {setProvider.error && (
          <p className="mono text-[11.5px] text-crit" role="alert">
            {setProvider.error instanceof Error
              ? setProvider.error.message
              : 'No se pudo cambiar el proveedor.'}
          </p>
        )}
      </div>
    </Panel>
  )
}
