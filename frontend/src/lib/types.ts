/**
 * Purpose: TypeScript shapes for the Bloom Watch RD backend responses the
 *          frontend consumes. Field names mirror the Pydantic models, which keep
 *          the Spanish domain vocabulary on purpose (Predio, Zona, EstadoZona…).
 * Inputs:  n/a (type-only module).
 * Outputs: Exported interfaces + the DEMO_PREDIO_ID constant.
 */
import type { MetaOrigen } from './origen'

export type { MetaOrigen }

export const DEMO_PREDIO_ID = 'demo-predio'

export type Estado = 'optimo' | 'atencion' | 'critico'

export interface Coordenada {
  lat: number
  lon: number
}

export interface EstadoZona {
  zona_id: string
  timestamp: string
  estado: Estado
  score_salud: number
  factores_riesgo: string[]
}

export interface ZonaResumen {
  humedad_suelo_pct: number | null
  temperatura_c: number | null
  ultimo_riego: string | null
  horas_desde_riego: number | null
}

export interface ScadaZona {
  codigo: string
  fila: number
  columna: number
  poligono: Coordenada[]
  estado: EstadoZona
  resumen: ZonaResumen
}

export interface ScadaGrid {
  predio_id: string
  predio_nombre: string
  cultivo: string
  generado_en: string
  zonas: ScadaZona[]
}

export interface ZonaDetalle {
  codigo: string
  zona_id: string
  estado: EstadoZona
  humedad_suelo_pct: number | null
  temperatura_c: number | null
  ndvi: number | null
  ultimo_riego: string | null
  dosis_aplicada_l_m2: number | null
  generado_en: string
}

export interface PredioKpis {
  predio_id: string
  superficie_monitoreada_ha: number
  zonas_total: number
  zonas_en_alerta: number
  humedad_promedio_pct: number | null
  salud_general: number
  generado_en: string
}

export interface Alerta {
  id: string
  zona_id: string
  timestamp: string
  severidad: 'atencion' | 'critico'
  mensaje: string
  reconocida: boolean
}

export interface Recomendacion {
  id: string
  zona_id: string
  timestamp: string
  accion: string
  justificacion: string
  parametros: Record<string, unknown>
  confianza: number
  requiere_confirmacion_humana: true
  leyenda: string
  aprobada: boolean
  aprobada_por: string | null
  aprobada_en: string | null
  descartada: boolean
  descartada_en: string | null
}

export interface AcuseSistemaExterno {
  status: string
  recomendacion_id: string
  zona_id: string
  recibido_en: string
  accion_ejecutada: boolean
  riego_disparado: boolean
  canal: string
  detalle: string
}

export interface AprobacionResultado {
  recomendacion: Recomendacion
  acuse: AcuseSistemaExterno
}

export interface IntervaloPrediccion {
  horizonte: string
  valor: number | null
  minimo: number | null
  maximo: number | null
  confianza: number
  unidad: string
}

export interface RiesgoCritico {
  horizonte_h: number
  probabilidad: number
  confianza: number
  modelo: string
}

export interface PrediccionZona {
  zona_codigo: string
  zona_id: string
  generado_en: string
  humedad_suelo_pct: IntervaloPrediccion[]
  score_salud: IntervaloPrediccion[]
  riesgo_critico_48h: RiesgoCritico
}

export interface RankingRiesgoRow {
  zona_codigo: string
  probabilidad: number
  confianza: number
  modelo: string
  estado_actual: Estado
  humedad_actual_pct: number | null
}

export interface RiegoProgramadoEvento {
  zona_codigo: string
  dosis_l_m2: number
  hora: string
}

export interface RiegoProgramadoDia {
  fecha: string
  eventos: RiegoProgramadoEvento[]
  dosis_total_l_m2: number
}

export interface PrediccionPredio {
  predio_id: string
  generado_en: string
  ranking_riesgo_48h: RankingRiesgoRow[]
  riego_programado: RiegoProgramadoDia[]
}

// --- Proyección de horizonte · fenología · precisión del modelo (rediseño
//     "Predicción & riego"). Espejo de backend/app/models/prediccion.py §4.5. ---

export interface PuntoProyeccion {
  dia: number // 1..N desde hoy
  fecha: string
  valor: number
  minimo: number
  maximo: number
  confianza: number // 0..1
}

export interface HitoProyeccion {
  nombre: string
  dia: number
  fecha: string
}

export interface ProyeccionZona {
  zona_codigo: string
  zona_id: string
  generado_en: string
  horizonte_dias: number
  metrica: 'score_salud'
  con_recomendacion: PuntoProyeccion[]
  sin_intervencion: PuntoProyeccion[]
  diferencia_proyectada: number // con - sin, al día horizonte
  hitos: HitoProyeccion[]
}

export interface HitoFenologico {
  nombre: 'trasplante' | 'floracion' | 'maduracion' | 'cosecha'
  dia_estimado: number
  dia_min: number
  dia_max: number
  fecha_estimada: string
  alcanzado: boolean
}

export interface FenologiaZona {
  zona_codigo: string
  generado_en: string
  cultivo: string
  base_c: number
  dia_actual: number // día de ciclo hoy (trasplante = 0)
  gdd_acumulado: number
  gdd_por_dia_reciente: number
  hitos: HitoFenologico[]
}

export interface PuntoPrecision {
  fecha: string
  predicho: number
  real: number
  error_abs: number
}

export interface PrecisionHistorica {
  zona_codigo: string
  generado_en: string
  horizonte_evaluado_dias: number
  puntos: PuntoPrecision[]
  error_promedio_pct: number
}

export interface ConfianzaZonaRow {
  zona_codigo: string
  confianza: number // 0..1, confianza de la proyección a 7 días
}

export interface SeriePunto {
  fecha: string
  ndvi: number | null
  humedad_suelo_pct: number
  temperatura_c: number
}

export interface RiegoDia {
  fecha: string
  eventos: number
  dosis_total_l_m2: number
}

export interface DistribucionEstados {
  optimo: number
  atencion: number
  critico: number
}

export interface EventoOperativoRow {
  id: string
  zona_codigo: string
  timestamp: string
  tipo: 'riego' | 'fertilizacion' | 'tratamiento'
  dosis_l_m2: number
  origen: 'sistema_externo' | 'manual'
}

export interface HistorialPredio {
  predio_id: string
  desde: string
  hasta: string
  zona_codigos: string[]
  series: SeriePunto[]
  riego_por_dia: RiegoDia[]
  distribucion: DistribucionEstados
  eventos: EventoOperativoRow[]
}

export interface ReglaAutomatizacion {
  id: string
  nombre: string
  descripcion: string
  tipo: 'alerta' | 'recomendacion'
  severidad: 'atencion' | 'critico' | 'n/a'
  umbral_campo: string | null
  activa: boolean
}

export interface UmbralesCultivo {
  cultivo: string
  humedad_optima_min_pct: number
  humedad_optima_max_pct: number
  tolerancia_humedad_pct: number
  umbral_termico_c: number
  rango_estres_termico_c: number
  ndvi_minimo: number
  ndvi_saludable: number
  dias_sin_riego_criticos: number
  modificado: boolean
}

export interface AutomatizacionConfig {
  reglas: ReglaAutomatizacion[]
  umbrales_por_cultivo: UmbralesCultivo[]
}

export interface DispositivoEstado {
  device_id: string
  zona_codigo: string
  last_seen: string
  bateria_pct: number
  rssi: number
  estado_bateria: 'ok' | 'baja' | 'critica'
  calidad_senal: 'buena' | 'media' | 'debil'
  en_linea: boolean
  origen: 'reportado' | 'demo'
}

export interface ProviderOpcion {
  id: string
  nombre: string
  feed: 'remote' | 'operational'
  configurado: boolean
  activo: boolean
}

export interface ZonaConfigRow {
  codigo: string
  fila: number
  columna: number
  superficie_ha: number
}

export interface PredioConfig {
  id: string
  nombre: string
  cultivo: string
  superficie_ha: number
  fecha_siembra: string
  lat: number
  lon: number
  zonas: ZonaConfigRow[]
}

export interface ConfiguracionSnapshot {
  demo_mode: boolean
  predio: PredioConfig
  dispositivos: DispositivoEstado[]
  providers: ProviderOpcion[]
}

export interface FaseLunar {
  fase: string
  iluminacion_pct: number
}

export interface CalidadTierra {
  nivel: 'buena' | 'regular' | 'pobre'
  indice: number
  basis: string
}

export interface AmbienteTerreno {
  lat: number
  lon: number
  hectareas: number
  ndvi: number
  ndwi: number
  ndvi_serie_14d: number[]
  humedad_suelo_pct: number
  temperatura_c: number
  et0_mm: number
  lluvia_mm_prox_24h: number
  fase_lunar: FaseLunar
  calidad_tierra: CalidadTierra
  origen: MetaOrigen
  origen_clima: MetaOrigen
  sintetico: boolean
}

export interface TerrenoRegistrado {
  id: string
  codigo: string
  nombre: string
  cultivo: string
  poligono: Coordenada[]
  hectareas: number
  registrado_en: string
}

// --- Mapa de cultivos ---

export interface ZonaVerde {
  id: string
  nombre: string
  centro: Coordenada
  poligono: Coordenada[]
  hectareas: number
  ndvi: number
  ndwi: number
  ndvi_serie_14d: number[]
  humedad_suelo_pct: number
  temperatura_c: number
  et0_mm: number
  lluvia_mm_prox_24h: number
  calidad_tierra: CalidadTierra
  fase_lunar: FaseLunar
  origen: MetaOrigen
  origen_clima: MetaOrigen
  sintetico: boolean
}

export interface ZonasVerdesResponse {
  bbox: number[]
  generado_en: string
  zonas: ZonaVerde[]
}

// --- Vista satelital: capturas + capas de tiles ---

export interface CapturaSatelital {
  fecha: string
  nubosidad_pct: number
  fuente: string
}

export interface TileLayer {
  id: string
  nombre: string
  url_template: string
  attribution: string
  tipo: 'visual' | 'indice'
}

/** Grid label ("B2") from a demo zona id ("demo-predio-b2"). */
export function codigoFromZonaId(zonaId: string): string {
  const tail = zonaId.split('-').pop() ?? zonaId
  return tail.toUpperCase()
}

// --- Riesgos screen (tablero de riesgo, mapa de sequía, reincidencia,
//     simulador). Espejo de backend/app/models/riesgo.py §3.3. ---

export type Horizonte = '24h' | '7d' | '30d'

export interface RiesgoZonaRow {
  zona_codigo: string
  deficit_hidrico_mm: number
  deficit_pct: number // 0..1
  desvio_plan_ejecutado_pct: number // negativo = sub-ejecución
  prioridad: number
  severidad: number // 0..1
  estado_actual: Estado
}

export interface RiesgoPredioKpis {
  litros_en_riesgo: number
  zonas_riesgo_alto: number
  deficit_total_mm: number
}

export interface RiesgoPredio {
  predio_id: string
  generado_en: string
  horizonte: Horizonte
  zonas: RiesgoZonaRow[]
  kpis: RiesgoPredioKpis
}

export interface MapaSequiaCelda {
  zona_codigo: string
  fila: number
  columna: number
  intensidad: number // 0..1
}

export interface ReincidenciaZona {
  zona_codigo: string
  tipo: 'sub_riego' | 'sobre_riego' | 'estres_termico'
  ocurrencias: string[]
  conteo: number // >= 2
  tendencia: 'acelera' | 'estable' | 'espacia'
  clasificacion: 'hardware' | 'agronomico'
  recomendacion_id: string | null
}

export interface PlanEjecutadoDia {
  fecha: string
  recomendada_l_m2: number
  ejecutada_l_m2: number
}

export interface BalanceHidricoDia {
  fecha: string
  demanda_mm: number
  aporte_mm: number
  deficit_acum_mm: number
}

export interface RiesgoDetalleZona {
  zona_codigo: string
  generado_en: string
  horizonte: Horizonte
  plan_vs_ejecutado: PlanEjecutadoDia[]
  balance_hidrico: BalanceHidricoDia[]
  reincidencia: ReincidenciaZona | null
}

export interface PuntoSimulacion {
  dia: number
  fecha: string
  humedad_pct: number
  minimo: number
  maximo: number
}

export interface SimulacionZona {
  zona_codigo: string
  generado_en: string
  dosis_l_m2: number
  horizonte: '7d' | '30d'
  puntos: PuntoSimulacion[]
  lluvia_mm_horizonte: number
  desperdicio: boolean
  mensaje: string
  dosis_sugerida: number
}

/** Server-side compositing input (models/clima.py); included for completeness
 *  per spec §3.3 — not fetched directly by any Riesgos hook. */
export interface PrecipitacionDia {
  fecha: string
  mm_esperados: number
  probabilidad: number
}

// --- Monitoreo de cultivos screen (flota de dispositivos, detalle de
//     dispositivo). Espejo de backend/app/models/configuracion.py,
//     backend/app/models/telemetry.py y backend/app/models/remoto.py. ---

export interface LecturaRemota {
  id: string
  zona_id: string
  timestamp: string
  ndvi: number | null
  humedad_suelo_pct: number
  temperatura_c: number
  fuente: 'satelital' | 'sensor' | 'demo'
}

export interface LocalThresholds {
  humedad_suelo_pct_min: number
  temperatura_c_max: number
  bateria_pct_low: number
}

export interface DeviceConfig {
  sampling_interval_seconds: number
  low_power_mode: boolean
  local_thresholds: LocalThresholds
}

export interface FlotaDispositivos {
  predio_id: string
  generado_en: string
  dispositivos: DispositivoEstado[]
}

export interface DispositivoDetalle {
  device_id: string
  zona_codigo: string
  nombre: string
  estado: DispositivoEstado
  config: DeviceConfig
  ultima_lectura_sensor: LecturaRemota | null
  historial: SeriePunto[]
  contexto_cultivo: ZonaDetalle
  recomendacion_activa_id: string | null
  generado_en: string
}
