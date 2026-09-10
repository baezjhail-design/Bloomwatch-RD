/**
 * Purpose: The collapsible tool rail for the satellite view. A toggle expands it
 *          to icon + label rows grouped Dibujo / Medición / Capas·Datos, or
 *          collapses it to a 48 px icon rail with left-side tooltips. All state
 *          lives in useMapTools; only one drawing tool is armed at a time.
 * Inputs:  useMapTools (armed tool, expanded flag, layer, scada toggle).
 * Outputs: an <aside role="toolbar">.
 */
import {
  Boxes,
  ChevronsRight,
  Crosshair,
  Download,
  History,
  Layers,
  type LucideIcon,
  MapPin,
  Pencil,
  Ruler,
  Square,
} from 'lucide-react'

import { cn } from '@/lib/cn'

import { type ToolId, useMapTools } from './useMapTools'

interface ToolDef {
  id: Exclude<ToolId, null>
  label: string
  tip: string
  icon: LucideIcon
}

const GROUPS: { heading: string; tools: ToolDef[] }[] = [
  {
    heading: 'Dibujo',
    tools: [
      { id: 'polygon', label: 'Lápiz / polígono', tip: 'Lápiz / polígono', icon: Pencil },
      { id: 'rectangle', label: 'Rectángulo', tip: 'Rectángulo', icon: Square },
      {
        id: 'coordinate',
        label: 'Buscar coordenadas',
        tip: 'Buscar coordenadas',
        icon: Crosshair,
      },
    ],
  },
  {
    heading: 'Medición',
    tools: [
      { id: 'ruler', label: 'Regla', tip: 'Regla — distancia y área', icon: Ruler },
      {
        id: 'compare',
        label: 'Comparar fechas',
        tip: 'Comparador temporal (2 pasadas)',
        icon: History,
      },
      { id: 'pin', label: 'Pin de inspección', tip: 'Pin de inspección + nota', icon: MapPin },
    ],
  },
  {
    heading: 'Capas · Datos',
    tools: [
      {
        id: 'layers',
        label: 'Capas / índices',
        tip: 'Capas — NDVI · NDWI · color real · térmico',
        icon: Layers,
      },
      { id: 'scada', label: 'Zonas SCADA', tip: 'Mostrar / ocultar zonas SCADA', icon: Boxes },
      { id: 'export', label: 'Exportar', tip: 'Exportar — GeoJSON + PNG', icon: Download },
    ],
  },
]

export function MapToolbar() {
  const expanded = useMapTools((s) => s.expanded)
  const toggleExpanded = useMapTools((s) => s.toggleExpanded)
  const activeTool = useMapTools((s) => s.activeTool)
  const setTool = useMapTools((s) => s.setTool)
  const showScadaZones = useMapTools((s) => s.showScadaZones)
  const toggleScadaZones = useMapTools((s) => s.toggleScadaZones)

  function onToolClick(id: ToolDef['id']) {
    if (id === 'scada') {
      toggleScadaZones()
      return
    }
    setTool(id)
  }

  function isPressed(id: ToolDef['id']): boolean {
    if (id === 'scada') return showScadaZones
    return activeTool === id
  }

  return (
    <aside
      role="toolbar"
      aria-label="Herramientas del mapa"
      aria-orientation="vertical"
      className="glass reg sticky top-4 flex flex-col gap-0.5 rounded-[10px] p-[5px]"
    >
      <button
        type="button"
        aria-expanded={expanded}
        onClick={toggleExpanded}
        className="flex h-8 items-center gap-2 rounded-[4px] px-[7px] text-ink-3 transition-colors hover:bg-panel-2 hover:text-ink"
      >
        <ChevronsRight
          className={cn(
            'size-[15px] shrink-0 transition-transform duration-[420ms] ease-[cubic-bezier(0.16,1,0.3,1)]',
            expanded && 'rotate-180',
          )}
          strokeWidth={2.2}
        />
        <span
          className={cn(
            'mono overflow-hidden whitespace-nowrap text-[10.5px] font-bold uppercase tracking-[0.1em] transition-[max-width,opacity] duration-300 ease-[cubic-bezier(0.16,1,0.3,1)]',
            expanded ? 'max-w-[150px] opacity-100' : 'max-w-0 opacity-0',
          )}
        >
          Herramientas
        </span>
      </button>

      {GROUPS.map((group, gi) => (
        <div key={group.heading}>
          {gi > 0 && <div className="mx-1.5 my-1 h-px bg-hair-2" />}
          <p
            className={cn(
              'mono overflow-hidden px-2 pb-[3px] pt-1.5 text-[9.5px] font-bold uppercase tracking-[0.12em] text-ink-4 transition-[max-height,opacity] duration-300',
              expanded ? 'max-h-6 opacity-100' : 'max-h-0 opacity-0',
            )}
          >
            {group.heading}
          </p>
          {group.tools.map((tool) => {
            const pressed = isPressed(tool.id)
            return (
              <button
                key={tool.id}
                type="button"
                aria-pressed={pressed}
                aria-label={tool.label}
                onClick={() => onToolClick(tool.id)}
                className={cn(
                  'group relative flex h-9 items-center gap-[9px] rounded-[4px] border border-transparent px-2 text-ink-2 transition-[background-color,color,transform] duration-150',
                  'hover:translate-x-px hover:bg-panel-2 hover:text-ink',
                  'focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent focus-visible:outline-offset-1',
                  pressed && 'border-accent/40 bg-accent-soft text-accent',
                )}
              >
                {pressed && (
                  <span className="absolute -left-[5px] top-1/2 w-0.5 -translate-y-1/2 animate-[bar-in_280ms_cubic-bezier(0.16,1,0.3,1)_forwards] rounded-sm bg-accent" />
                )}
                <tool.icon
                  className="size-[17px] shrink-0 transition-transform duration-150 group-hover:scale-110"
                  strokeWidth={2}
                />
                <span
                  className={cn(
                    'overflow-hidden whitespace-nowrap text-[12px] transition-[max-width,opacity] duration-300 ease-[cubic-bezier(0.16,1,0.3,1)]',
                    expanded ? 'max-w-[150px] opacity-100' : 'max-w-0 opacity-0',
                  )}
                >
                  {tool.label}
                </span>
                {!expanded && (
                  <span
                    role="tooltip"
                    className="pointer-events-none absolute right-[calc(100%+12px)] top-1/2 z-40 -translate-y-1/2 translate-x-1 whitespace-nowrap rounded-[4px] bg-ink px-2 py-1 text-[11px] font-medium text-white opacity-0 shadow-[0_8px_20px_-6px_rgba(0,0,0,0.32)] transition-[opacity,transform] duration-150 group-hover:translate-x-0 group-hover:opacity-100 group-focus-visible:translate-x-0 group-focus-visible:opacity-100"
                  >
                    {tool.tip}
                    <span className="absolute left-full top-1/2 -translate-y-1/2 border-[5px] border-transparent border-l-ink" />
                  </span>
                )}
              </button>
            )
          })}
        </div>
      ))}
    </aside>
  )
}
