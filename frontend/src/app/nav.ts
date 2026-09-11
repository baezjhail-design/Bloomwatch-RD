/**
 * Purpose: Single source of truth for the app's navigation: the ordered list of
 *          screens, their routes, sidebar grouping and icons. The sidebar, the
 *          router and the topbar title all read from here so they never drift.
 * Inputs:  none.
 * Outputs: NAV_GROUPS (grouped items) and NAV_ITEMS (flat), plus types.
 */
import {
  Activity,
  Boxes,
  Cpu,
  LayoutDashboard,
  LineChart,
  type LucideIcon,
  Radio,
  Satellite,
  Settings,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'

export interface NavItem {
  path: string
  label: string
  icon: LucideIcon
  /** Short line shown as the screen's subtitle in the topbar. */
  blurb: string
}

export interface NavGroup {
  /** Group heading in the sidebar; null for the top-level Dashboard link. */
  heading: string | null
  items: NavItem[]
}

export const NAV_GROUPS: NavGroup[] = [
  {
    heading: null,
    items: [
      {
        path: '/',
        label: 'Dashboard',
        icon: LayoutDashboard,
        blurb: 'Estado general del predio en una pantalla',
      },
    ],
  },
  {
    heading: 'Monitoreo',
    items: [
      {
        path: '/scada',
        label: 'Mapa SCADA',
        icon: Boxes,
        blurb: 'Grilla de zonas por estado, detalle y alertas',
      },
      {
        path: '/mapa',
        label: 'Mapa de cultivos',
        icon: Satellite,
        blurb: 'Mapa satelital, selección de zonas verdes y alta al SCADA',
      },
      {
        path: '/historial',
        label: 'Historial y tendencias',
        icon: LineChart,
        blurb: 'Evolución de NDVI, humedad, temperatura y riego',
      },
    ],
  },
  {
    heading: 'Inteligencia',
    items: [
      {
        path: '/recomendaciones',
        label: 'Recomendaciones IA',
        icon: Sparkles,
        blurb: 'Sugerencias por zona — la decisión la toma el profesional',
      },
      {
        path: '/prediccion',
        label: 'Predicción & riego',
        icon: Activity,
        blurb: 'Proyección de salud a 7–90 días, hitos del cultivo y precisión del modelo',
      },
      {
        path: '/riesgos',
        label: 'Riesgos',
        icon: ShieldAlert,
        blurb: 'Tablero de riesgo por zona, reincidencia y simulador de riego',
      },
      {
        path: '/monitoreo',
        label: 'Monitoreo de cultivos',
        icon: Radio,
        blurb: 'Flota de dispositivos ESP32: batería, señal y detalle por sensor',
      },
    ],
  },
  {
    heading: 'Operación',
    items: [
      {
        path: '/automatizacion',
        label: 'Automatización',
        icon: Cpu,
        blurb: 'Reglas de alerta y recomendación con umbrales por cultivo',
      },
    ],
  },
  {
    heading: 'Sistema',
    items: [
      {
        path: '/configuracion',
        label: 'Configuración',
        icon: Settings,
        blurb: 'Predios y zonas, dispositivos ESP32 y proveedor de datos',
      },
    ],
  },
]

export const NAV_ITEMS: NavItem[] = NAV_GROUPS.flatMap((group) => group.items)
