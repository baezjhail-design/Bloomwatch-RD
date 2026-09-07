/**
 * Purpose: Sortable log of operational events for the period, exportable to CSV.
 *          Click a column header to sort; the CSV export writes exactly the rows
 *          currently shown, in the current order.
 * Inputs:  EventoOperativoRow[].
 * Outputs: A glass panel with the table + an export button.
 */
import { Download } from 'lucide-react'
import { useMemo, useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'
import { dateTime, num } from '@/lib/format'
import type { EventoOperativoRow } from '@/lib/types'

type SortKey = 'timestamp' | 'zona_codigo' | 'tipo' | 'dosis_l_m2' | 'origen'
type SortDir = 'asc' | 'desc'

const COLUMNS: { key: SortKey; label: string; numeric?: boolean }[] = [
  { key: 'timestamp', label: 'Fecha y hora' },
  { key: 'zona_codigo', label: 'Zona' },
  { key: 'tipo', label: 'Tipo' },
  { key: 'dosis_l_m2', label: 'Dosis (L/m²)', numeric: true },
  { key: 'origen', label: 'Origen' },
]

const ORIGEN_LABEL: Record<string, string> = {
  sistema_externo: 'Sistema externo',
  manual: 'Manual',
}

interface EventLogTableProps {
  eventos: EventoOperativoRow[]
}

export function EventLogTable({ eventos }: EventLogTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>('timestamp')
  const [sortDir, setSortDir] = useState<SortDir>('desc')

  const rows = useMemo(() => {
    const copy = [...eventos]
    copy.sort((a, b) => {
      const av = a[sortKey]
      const bv = b[sortKey]
      const cmp = typeof av === 'number' && typeof bv === 'number' ? av - bv : String(av).localeCompare(String(bv))
      return sortDir === 'asc' ? cmp : -cmp
    })
    return copy
  }, [eventos, sortKey, sortDir])

  function sortBy(key: SortKey) {
    if (key === sortKey) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir(key === 'timestamp' || key === 'dosis_l_m2' ? 'desc' : 'asc')
    }
  }

  function exportCsv() {
    const header = ['fecha_hora', 'zona', 'tipo', 'dosis_l_m2', 'origen']
    const lines = rows.map((r) =>
      [
        new Date(r.timestamp).toISOString(),
        r.zona_codigo,
        r.tipo,
        String(r.dosis_l_m2),
        r.origen,
      ].join(','),
    )
    const blob = new Blob([[header.join(','), ...lines].join('\n')], {
      type: 'text/csv;charset=utf-8',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `eventos-operativos.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Panel
      index="04"
      title={`Eventos operativos · ${eventos.length}`}
      action={
        <button
          type="button"
          onClick={exportCsv}
          disabled={eventos.length === 0}
          className="flex items-center gap-1.5 rounded-[6px] border border-hair-2 bg-panel-2 px-2.5 py-1 text-[11px] font-semibold text-ink-2 transition-colors hover:text-ink disabled:opacity-50"
        >
          <Download className="size-3.5" strokeWidth={2} />
          Exportar CSV
        </button>
      }
    >
      <div className="max-h-[420px] overflow-auto">
        <table className="w-full min-w-[560px] border-collapse text-left">
          <thead className="sticky top-0 bg-panel-solid">
            <tr>
              {COLUMNS.map((col) => (
                <th
                  key={col.key}
                  className={cn(
                    'border-b border-hair-2 px-2 py-2 text-[10.5px] uppercase tracking-[0.08em] text-ink-3',
                    col.numeric && 'text-right',
                  )}
                >
                  <button
                    type="button"
                    onClick={() => sortBy(col.key)}
                    className="inline-flex items-center gap-1 font-bold hover:text-ink"
                  >
                    {col.label}
                    {sortKey === col.key && (
                      <span aria-hidden>{sortDir === 'asc' ? '▲' : '▼'}</span>
                    )}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-b border-hair last:border-b-0">
                <td className="mono px-2 py-1.5 text-[11.5px] text-ink-2">{dateTime(r.timestamp)}</td>
                <td className="mono px-2 py-1.5 text-[11.5px] font-bold text-ink">{r.zona_codigo}</td>
                <td className="px-2 py-1.5 text-[12px] capitalize text-ink-2">{r.tipo}</td>
                <td className="mono px-2 py-1.5 text-right text-[11.5px] text-ink-2">
                  {num(r.dosis_l_m2, 2)}
                </td>
                <td className="px-2 py-1.5 text-[12px] text-ink-2">
                  {ORIGEN_LABEL[r.origen] ?? r.origen}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  )
}
