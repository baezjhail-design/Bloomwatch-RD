/**
 * Purpose: Client state for the satellite view's tool rail. Which tool is armed,
 *          whether the rail is expanded, the active tile layer, dropped
 *          inspection pins, the measure path, and a small undo/redo stack for
 *          the polygon being drawn. Only one drawing tool is ever armed at once;
 *          arming a new drawing tool clears any in-progress geometry.
 * Inputs:  set/toggle calls from MapToolbar and the tool components.
 * Outputs: the useMapTools zustand hook.
 */
import { create } from 'zustand'

export type ToolId =
  | 'polygon'
  | 'rectangle'
  | 'coordinate'
  | 'ruler'
  | 'compare'
  | 'pin'
  | 'layers'
  | 'scada'
  | 'export'
  | null

/** Tools that put the map into a draw mode -- mutually exclusive. */
const DRAW_TOOLS: ReadonlySet<ToolId> = new Set<ToolId>(['polygon', 'rectangle', 'ruler', 'pin'])

export interface Pin {
  id: string
  lat: number
  lon: number
  nota: string
}

type LatLng = [number, number]

interface MapToolsState {
  expanded: boolean
  activeTool: ToolId
  activeLayer: string // 'base' | a TileLayer id
  showScadaZones: boolean
  pins: Pin[]
  measurePath: LatLng[]
  drawVertices: LatLng[]
  redoStack: LatLng[]

  toggleExpanded: () => void
  setTool: (tool: ToolId) => void
  setLayer: (id: string) => void
  toggleScadaZones: () => void

  addPin: (lat: number, lon: number) => void
  updatePinNote: (id: string, nota: string) => void
  removePin: (id: string) => void

  addMeasurePoint: (p: LatLng) => void
  clearMeasure: () => void

  pushVertex: (p: LatLng) => void
  undoVertex: () => void
  redoVertex: () => void
  clearDraw: () => void
}

export const useMapTools = create<MapToolsState>((set) => ({
  expanded: false,
  activeTool: 'polygon',
  activeLayer: 'base',
  showScadaZones: true,
  pins: [],
  measurePath: [],
  drawVertices: [],
  redoStack: [],

  toggleExpanded: () => set((s) => ({ expanded: !s.expanded })),

  setTool: (tool) =>
    set((s) => {
      const leavingDraw = DRAW_TOOLS.has(s.activeTool) && s.activeTool !== tool
      return {
        activeTool: s.activeTool === tool ? null : tool,
        // Switching between draw tools discards a half-drawn shape.
        ...(leavingDraw ? { drawVertices: [], redoStack: [], measurePath: [] } : {}),
      }
    }),

  setLayer: (id) => set({ activeLayer: id }),
  toggleScadaZones: () => set((s) => ({ showScadaZones: !s.showScadaZones })),

  addPin: (lat, lon) =>
    set((s) => ({
      pins: [...s.pins, { id: `pin-${Date.now()}`, lat, lon, nota: '' }],
    })),
  updatePinNote: (id, nota) =>
    set((s) => ({ pins: s.pins.map((p) => (p.id === id ? { ...p, nota } : p)) })),
  removePin: (id) => set((s) => ({ pins: s.pins.filter((p) => p.id !== id) })),

  addMeasurePoint: (p) => set((s) => ({ measurePath: [...s.measurePath, p] })),
  clearMeasure: () => set({ measurePath: [] }),

  pushVertex: (p) => set((s) => ({ drawVertices: [...s.drawVertices, p], redoStack: [] })),
  undoVertex: () =>
    set((s) => {
      if (s.drawVertices.length === 0) return s
      const last = s.drawVertices[s.drawVertices.length - 1]
      return {
        drawVertices: s.drawVertices.slice(0, -1),
        redoStack: [...s.redoStack, last],
      }
    }),
  redoVertex: () =>
    set((s) => {
      if (s.redoStack.length === 0) return s
      const v = s.redoStack[s.redoStack.length - 1]
      return { redoStack: s.redoStack.slice(0, -1), drawVertices: [...s.drawVertices, v] }
    }),
  clearDraw: () => set({ drawVertices: [], redoStack: [] }),
}))
