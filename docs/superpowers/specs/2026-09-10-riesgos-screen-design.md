# Pantalla "Riesgos" (`/riesgos`) — diseño (Fase D)

Fecha: 2026-09-10
Estado: aprobado (diseño). Pendiente: implementación.

## 1. Contexto y objetivo

El mockup Fase D define dos pantallas hermanas: "Predicciones" (ya implementada)
y "Riesgos" (7 apartados, nunca construida en React). El pedido: construir
"Riesgos" **consolidando** la redundancia detectada —"plan vs ejecutado",
"nivel de riesgo hídrico por zona" y "cola de prioridad 24h" cuentan la misma
historia tres veces— y que la pantalla cumpla su función: guía visual única de
las zonas de mayor riesgo, detección de sequía en un plazo elegido, y alimentar
al motor de recomendación con **historial y reincidencia**, no sólo el estado
puntual.

Alcance de este pase: **sólo la pantalla "Riesgos" (Partes A–F)**. No se toca
"Predicciones".

## 2. No-objetivos y restricciones

- No se cambia el cálculo de riesgo, el balance hídrico, el forecast de lluvia
  ni el motor de recomendación de la Fase 5. Sólo callers nuevos que
  reproyectan y agregan lo que ya existe.
- La leyenda "la decisión final y su ejecución corresponden al profesional a
  cargo" (`LEYENDA_SUGERENCIA`) queda visible en el simulador y en cualquier
  flujo aprobar/descartar.
- Responsive: bajo `lg` el tablero de riesgo colapsa a lista simple sin perder
  el orden por severidad ni el acceso al detalle por zona; el heatmap pasa a
  scroll horizontal propio.
- `prefers-reduced-motion` respetado (CSS global + `useReducedMotion()`).
- Coherencia total con "Predicciones": mismos design tokens, tipografía,
  jerarquía de números grandes, badges de origen del dato.

## 3. Backend — router nuevo `app/api/riesgos.py`

Todo `GET`, read-only, `clock.now()`, `predio_id`/`codigo` con el patrón
existente, 404 `PredioNotFound`/`ZonaNotFound`. La lógica vive en un
`services/riesgo_service.py` nuevo; el router sólo valida y delega
(regla dura de CLAUDE.md).

Horizonte: `Literal["24h", "7d", "30d"]` → `(horas)` = 24 / 168 / 720.

### 3.1 Extensión del proveedor de clima (plomería de datos, no cálculo de riesgo)

- `app/models/clima.py`: nuevo `PrecipitacionDia(fecha: date, mm_esperados: float,
  probabilidad: float)`.
- `app/providers/base.py` `ClimateDataProvider` Protocol: nuevo método
  `get_precipitacion_diaria(lat: float, lon: float, dias: int) -> list[PrecipitacionDia]`.
- `DemoClimateProvider`: implementación determinista (semilla por `(lat, lon,
  día)`), ~1 de cada 4 días con lluvia, mm log-normalish acotado.
- `OpenMeteoProvider`: stub que levanta `ProviderNotConfigured` (patrón "stubs
  reales" del repo). El factory ya sirve el demo fuera de `OPEN_METEO_ENABLED`.

### 3.2 `services/riesgo_service.py`

Constantes: `_KC = 1.0` (coeficiente de cultivo; documentado como simplificación
—un `Kc` por etapa fenológica llega después). `_HORIZONTE_HORAS = {"24h":24,
"7d":168,"30d":720}`.

Funciones:

- `_demanda_hidrica_mm(clima_horas, horas)` = `Σ et0_mm · _KC` sobre la ventana.
- `_aporte_hidrico_mm(eventos_riego, precip_diaria, desde, hasta)` = `Σ dosis_l_m2`
  (1 L/m² ≈ 1 mm) `+ Σ mm_esperados`.
- `_desvio_plan_ejecutado(codigo, remote, operational, desde, hasta, now)` — por
  día `d` de la ventana: replay `recommendation_service.build_recommendation`
  as-of `d` → `dosis_recomendada` (0 si la acción es "mantener"); `dosis_real` =
  Σ riego ejecutado ese día. `desvio_pct` = `media((real - recomendada) /
  max(recomendada, 0.5))`. Negativo = sub-ejecución.
- `severidad(deficit_pct, desvio_pct, estado, p_critico)` =
  `clip(0.4·deficit_pct + 0.2·min(1,|desvio_pct|) + 0.2·estado_peso + 0.2·p_critico, 0, 1)`
  con `estado_peso` = {optimo:0, atencion:0.5, critico:1}.
- `build_riesgo_predio(predio_id, remote, operational, climate, *, now, horizonte)
  -> RiesgoPredio` — una lectura bulk de los feeds, luego por zona arma
  `RiesgoZonaRow`; ordena por `severidad` ↓ y asigna `prioridad = i+1`. Rollup:
  `litros_en_riesgo` = Σ del déficit proyectado que la lluvia esperada NO cubre,
  en L (m³ → L); `zonas_riesgo_alto` = nº con `severidad ≥ 0.6`; `deficit_total_mm`.
- `build_mapa_sequia(...)` → `[MapaSequiaCelda(zona_codigo, fila, columna,
  intensidad)]`, `intensidad = deficit_pct` normalizado 0–1.
- `build_reincidencia(predio_id, ..., *, now, horizonte) -> list[ReincidenciaZona]`
  — replay `health_service.compute_estado_zona` día a día sobre la ventana; por
  día se clasifica `estado.factores_riesgo[0]`:
  `"humedad"/"riego"` con humedad < óptimo → `sub_riego`; humedad > óptimo+tol →
  `sobre_riego`; `"térmic"/"temperatura"` → `estres_termico`. Se agrupan las
  fechas por `(zona, tipo)`. `conteo = len(ocurrencias)`; `tendencia` = compara
  la media de los gaps de la primera mitad vs la segunda (`acelera` si los gaps
  recientes son < 0.8× los viejos, `espacia` si > 1.25×, si no `estable`).
  `clasificacion`: `sub_riego` con `conteo ≥ 3` y desvío de ejecución
  persistentemente negativo pese a recomendaciones → `hardware`; `sobre_riego`
  recurrente o `estres_termico` → `agronomico`. `recomendacion_id` = la rec
  activa de la zona (`recommendation_service.get`/`list_all` por zona) si su
  `parametros["tipo"]` matchea el tipo reincidente. Sólo se devuelven zonas con
  `conteo ≥ 2`.
- `build_riesgo_detalle(codigo, ..., *, now, horizonte) -> RiesgoDetalleZona` —
  para el drawer: `plan_vs_ejecutado: [{fecha, recomendada_l_m2, ejecutada_l_m2}]`
  día a día, `balance_hidrico: [{fecha, demanda_mm, aporte_mm, deficit_acum_mm}]`,
  y la `ReincidenciaZona` de esa zona (o `None`).
- `build_simulacion(codigo, ..., *, dosis_l_m2, horizonte, now) -> SimulacionZona`
  — proyección diaria de humedad de suelo: parte de `forecast.forecast_humedad`
  extendido a N días (reusa `fit_score`? no — humedad tiene su propio rate model;
  se evalúa `_feature_row` con un evento de riego sintético `dosis_l_m2` inyectado
  hoy) y **suma la lluvia esperada** (`get_precipitacion_diaria`) a la curva
  (`+= mm_esperados`, cap 100). Devuelve
  `puntos: [{dia, fecha, humedad_pct, minimo, maximo}]`, `desperdicio: bool`
  (algún punto supera `humedad_optima_max + tolerancia·0.5`), `mensaje` (texto
  accionable), `dosis_sugerida` (la que deja la curva dentro de óptimo dado el
  pronóstico).

### 3.3 Modelos nuevos — `app/models/riesgo.py`

```python
class RiesgoZonaRow(BaseModel):
    zona_codigo: str
    deficit_hidrico_mm: float
    deficit_pct: float = Field(ge=0.0, le=1.0)
    desvio_plan_ejecutado_pct: float          # negativo = sub-ejecución
    prioridad: int = Field(ge=1)
    severidad: float = Field(ge=0.0, le=1.0)
    estado_actual: Literal["optimo", "atencion", "critico"]

class RiesgoPredioKpis(BaseModel):
    litros_en_riesgo: float
    zonas_riesgo_alto: int
    deficit_total_mm: float

class RiesgoPredio(BaseModel):
    predio_id: str
    generado_en: datetime
    horizonte: Literal["24h", "7d", "30d"]
    zonas: list[RiesgoZonaRow]
    kpis: RiesgoPredioKpis

class MapaSequiaCelda(BaseModel):
    zona_codigo: str
    fila: int
    columna: int
    intensidad: float = Field(ge=0.0, le=1.0)

class OcurrenciaIncidente(BaseModel):
    fecha: date

class ReincidenciaZona(BaseModel):
    zona_codigo: str
    tipo: Literal["sub_riego", "sobre_riego", "estres_termico"]
    ocurrencias: list[date]
    conteo: int = Field(ge=2)
    tendencia: Literal["acelera", "estable", "espacia"]
    clasificacion: Literal["hardware", "agronomico"]
    recomendacion_id: str | None = None

class PlanEjecutadoDia(BaseModel):
    fecha: date
    recomendada_l_m2: float
    ejecutada_l_m2: float

class BalanceHidricoDia(BaseModel):
    fecha: date
    demanda_mm: float
    aporte_mm: float
    deficit_acum_mm: float

class RiesgoDetalleZona(BaseModel):
    zona_codigo: str
    generado_en: datetime
    horizonte: Literal["24h", "7d", "30d"]
    plan_vs_ejecutado: list[PlanEjecutadoDia]
    balance_hidrico: list[BalanceHidricoDia]
    reincidencia: ReincidenciaZona | None

class PuntoSimulacion(BaseModel):
    dia: int
    fecha: date
    humedad_pct: float
    minimo: float
    maximo: float

class SimulacionZona(BaseModel):
    zona_codigo: str
    generado_en: datetime
    dosis_l_m2: float
    horizonte: Literal["7d", "30d"]
    puntos: list[PuntoSimulacion]
    lluvia_mm_horizonte: float
    desperdicio: bool
    mensaje: str
    dosis_sugerida: float
```

Exportar en `app/models/__init__.py`. `PrecipitacionDia` va en `models/clima.py`
y se exporta también.

### 3.4 Endpoints — `app/api/riesgos.py` (router nuevo, registrado en `main.py`)

| Ruta | Response model | Query |
|---|---|---|
| `GET /api/predios/{predio_id}/riesgo` | `RiesgoPredio` | `horizonte: Literal["24h","7d","30d"] = "7d"` |
| `GET /api/predios/{predio_id}/mapa-sequia` | `list[MapaSequiaCelda]` | `horizonte` idem |
| `GET /api/predios/{predio_id}/reincidencia` | `list[ReincidenciaZona]` | `horizonte` idem |
| `GET /api/zonas/{codigo}/riesgo-detalle` | `RiesgoDetalleZona` | `horizonte` idem, `predio_id=Query("demo-predio")` |
| `GET /api/zonas/{codigo}/simulacion` | `SimulacionZona` | `dosis_l_m2: float = Query(2.0, ge=0.0, le=8.0)`, `horizonte: Literal["7d","30d"]="7d"`, `predio_id` |

`main.py`: `app.include_router(riesgos_router)` junto a los demás.

### 3.5 Tests — `backend/tests/test_riesgos.py`

- `riesgo`: determinismo; `zonas` ordenadas por `severidad` desc y `prioridad`
  1..N sin huecos; `deficit_pct` y `severidad` en [0,1]; `kpis.zonas_riesgo_alto`
  == nº con severidad ≥ 0.6; 404 predio ghost.
- `mapa-sequia`: 24 celdas; `intensidad` en [0,1]; `(fila,columna)` coinciden con
  la grilla del predio; determinismo.
- `reincidencia`: sólo zonas con `conteo ≥ 2`; `len(ocurrencias) == conteo`;
  `tipo`/`tendencia`/`clasificacion` en sus enums; determinismo; una zona
  crónica del demo (C2 / E3) aparece.
- `simulacion`: `len(puntos) == dias`; subir `dosis_l_m2` ⇒ humedad proyectada
  media no decrece; un día con lluvia esperada alta + dosis alta ⇒
  `desperdicio == True`; `0 ≤ dosis_sugerida ≤ 8`; determinismo; 404 zona ghost.
- `precipitacion`: `test_demo_climate.py` gana un caso — `get_precipitacion_diaria`
  determinista, `len == dias`, `mm_esperados ≥ 0`, `0 ≤ probabilidad ≤ 1`.
- Regresión: `test_analysis`, `test_inteligencia`, `test_demo_climate`,
  `test_prediccion` verdes sin cambios de asserts.

## 4. Frontend — `frontend/src/features/riesgo/`

### 4.1 Estado (`RiskPage`)

- `horizonte: '24h' | '7d' | '30d'` (default `'7d'`).
- `zonaAbierta: string | null` — zona del drawer.
- `zonaSimulada: string | null` — default = `zonas[0].zona_codigo` del tablero;
  la fija un click en una fila del tablero o el selector propio del simulador.

### 4.2 Capa de datos

Tipos en `lib/types.ts` espejando §3.3. Hooks en `hooks/useRiesgo.ts`:
`useRiesgoPredio(horizonte)`, `useMapaSequia(horizonte)`,
`useReincidencia(horizonte)`, `useRiesgoDetalle(codigo, horizonte)`,
`useSimulacion(codigo, dosisLM2, horizonte)`. Idiom idéntico a `useRiesgo`/
`usePrediccion` (useQuery, queryKey con todos los params, `enabled: codigo != null`).

### 4.3 Primitiva nueva — `components/ui/Drawer.tsx`

Hoja lateral derecha sobre Radix Dialog (reusa foco/Escape/aria). Props:
`{ open, onOpenChange, title, children }`. `w-[min(560px,94vw)]`, entra
deslizando desde la derecha (`data-[state=open]:animate-[...]`), overlay igual al
de `Dialog`.

### 4.4 Componentes

| Componente | Rol / Parte | Datos |
|---|---|---|
| `RiskHorizonControl.tsx` | Barra sticky: segmented `24h / 7d / 30d`. Parte A. Presentacional. | — |
| `RiskKpiHeader.tsx` | Fila de KPIs con el patrón `KpiStrip`: **litros en riesgo de desperdicio** (protagonista, count-up), zonas en riesgo alto, déficit total del predio. Parte E. | `useRiesgoPredio` (`.kpis`) |
| `UnifiedRiskBoard.tsx` | **Hero** (Parte B): lista por zona ordenada por severidad. Cada fila = "ficha de riesgo": nº de prioridad · código · **una** barra de severidad compuesta (segmentos déficit / desvío) · chips compactos con `deficit_pct` y `desvío`. Click en fila → `onOpenZona(codigo)` + `onSimularZona(codigo)`. `layout` prop en las filas para animar el reorden al cambiar horizonte. | `useRiesgoPredio` |
| `DroughtHeatmap.tsx` | Grilla A1..F4 (layout de `ZoneSchematic` por `fila/columna`) recoloreada con **gradiente continuo** `--ok-tint → --crit` por `intensidad`. Hover eleva; click → `onSimularZona`. Distinta de los bloques discretos del Mapa SCADA. Va **dentro** de la tarjeta del tablero, debajo de la lista. | `useMapaSequia` |
| `RecurrenceCard.tsx` | **2ª pieza** (Parte C): por `ReincidenciaZona` — código + `tipo` + `conteo` grande; **mini-timeline horizontal** SVG con las `ocurrencias` como marcadores (dibujo progresivo), flecha de `tendencia`; badge `hardware`/`agronomico`; si hay `recomendacion_id`, enlace **"esta reincidencia generó 1 recomendación activa →"** que navega a `/recomendaciones` (o abre un `Dialog` con esa rec). | `useReincidencia` |
| `SimulatorCard.tsx` | Módulo único (Parte D): selector de zona (o sigue a `zonaSimulada`), slider de dosis 0–8 L/m², `Line` Chart.js de humedad proyectada **con la lluvia esperada ya plegada en la curva**, banda de riesgo (óptimo del cultivo sombreado), `mensaje` integrado, `dosis_sugerida` como marca en el slider. Al pie: la recomendación activa de la zona (`useZonaRecomendacion`) con botones **Aprobar / Descartar** (reusa `ApproveDialog` + `/api/recomendaciones/{id}/aprobar|descartar`) y la leyenda `LEYENDA_SUGERENCIA`. La curva sigue al slider en vivo (estado local, `queryKey` con `dosis` redondeada a 0.5). | `useSimulacion`, `useZonaRecomendacion` |
| `ZoneRiskDrawer.tsx` | `Drawer` con el detalle de `zonaAbierta`: `Bar` Chart.js plan-vs-ejecutado día a día, serie de balance hídrico (`deficit_acum_mm`), y la reincidencia de la zona. Este es el nivel de detalle que **deja de estar siempre visible**. | `useRiesgoDetalle` |
| `RiskPage.tsx` | Orquestador bento + estado + drawer. | `useRiesgoPredio` para el default de zona |

### 4.5 Nav / ruta

- `app/nav.ts`: item `/riesgos` en el grupo "Inteligencia", después de
  `/prediccion`. Label "Riesgos", icono `ShieldAlert` (lucide), blurb
  "Tablero de riesgo por zona, reincidencia y simulador de riego".
- `app/App.tsx`: `<Route path="riesgos" element={<RiskPage />} />`.

## 5. Bento (Parte F)

Grid 12-col:
- Fila 1: `RiskKpiHeader` — `col-span-12`.
- Fila 2: tarjeta del tablero (`UnifiedRiskBoard` + `DroughtHeatmap` dentro) —
  `col-span-12`, la más grande.
- Fila 3: `RecurrenceCard` `col-span-7` | `SimulatorCard` `col-span-5`.

Lenguajes visuales distintos: heatmap = gradiente continuo en grilla; timeline de
reincidencia = marcadores sobre una línea; barra de severidad del tablero =
segmentos apilados. Ninguno repite los bloques sólidos del Mapa SCADA.

## 6. Animación (framer-motion — Parte F.3)

- Entrada escalonada de los bloques principales (`staggerChildren`).
- **Layout animation** en las filas del tablero al reordenarse por cambio de
  horizonte (`<motion.li layout>`).
- Recolor del heatmap con `transition` de `background`.
- Timelines de reincidencia: dibujo progresivo al entrar (SVG `stroke-dashoffset`
  o Chart-less con `motion` en los marcadores).
- Curva del simulador: sigue al slider en vivo (re-fetch por `queryKey`,
  `keepPreviousData` para que no parpadee).
- Micro-interacciones de hover en filas del tablero y celdas del heatmap.
- Todo bajo `useReducedMotion()`.

## 7. Manejo de errores

Cada tarjeta envuelve su cuerpo en `QueryState`. Si el predio aún carga, el
tablero muestra su skeleton y el simulador deshabilita el slider. 404 → error en
la tarjeta, no rompe el resto. `dosis_l_m2` fuera de rango la acota el server.

## 8. Criterios de aceptación → dónde se cumplen

| # | Criterio | Cumplido por |
|---|---|---|
| 1 | plan-vs-ejecutado / nivel de riesgo / cola de prioridad unificados en un tablero por zona con drawer opcional | `UnifiedRiskBoard` (fila = ficha compuesta) + `ZoneRiskDrawer` (§4.4) |
| 2 | lluvia y simulador = un solo módulo | `SimulatorCard` con `get_precipitacion_diaria` plegado en la curva (§3.2, §4.4) |
| 3 | KPI de ahorro económico en la cabecera, no tarjeta | `RiskKpiHeader` con patrón `KpiStrip` (§4.4) |
| 4 | mapa de calor de sequía + tarjeta de reincidencia con timeline, ambos prominentes | `DroughtHeatmap` (en el hero) + `RecurrenceCard` (2ª pieza) (§5) |
| 5 | vínculo explícito reincidencia → recomendación | enlace "esta reincidencia generó 1 recomendación activa →" (§4.4) |
| 6 | selector de horizonte 24h/7d/30d que recalcula y reordena todo con transición | `RiskHorizonControl` + `queryKey` por horizonte + `layout` en las filas (§4.1, §6) |
| 7 | bento asimétrico, jerarquía por importancia, toda transición animada | §5 + §6 |

## 9. Secuencia de implementación

1. Backend: `PrecipitacionDia` + `get_precipitacion_diaria` (demo + stub OpenMeteo).
2. Backend: `models/riesgo.py` + export.
3. Backend: `services/riesgo_service.py` (déficit, desvío, severidad, reincidencia,
   mapa-sequía, simulación).
4. Backend: `api/riesgos.py` + registro en `main.py` + `tests/test_riesgos.py`.
   Regresión verde. **(subagente)**
5. Frontend: tipos + hooks (`useRiesgo.ts`) + `Drawer.tsx`. **(subagente)**
6. Frontend: `RiskHorizonControl`, `RiskKpiHeader`, `DroughtHeatmap`,
   `RecurrenceCard`, `ZoneRiskDrawer` (subagente con briefs); `UnifiedRiskBoard`
   y `SimulatorCard` a mano.
7. Frontend: `RiskPage` bento + nav/ruta.
8. Pase `frontend-design` + screenshots + **preliminar (artifact)**. Sin
   `npm run build` hasta OK de Jhail.

## 10. Riesgos y decisiones abiertas

- **`Kc = 1.0`**: simplificación del coeficiente de cultivo. Un `Kc` por etapa
  fenológica (ya hay bloque `fenologia` en `CropProfile`) es una mejora posterior.
- **Reincidencia fuera de demo**: requiere historial persistido; en demo se
  reconstruye del feed determinista. Documentado en el docstring.
- **`desvio_plan_ejecutado`**: el "plan" se reconstruye replayando
  `build_recommendation` as-of cada día; asume que la recomendación de entonces
  habría sido la misma que produce el motor hoy con los datos de entonces
  (verdadero en demo por determinismo).
- **Enlace a la recomendación** (criterio 5): en este pase navega a
  `/recomendaciones`; un deep-link a la rec puntual es mejora menor.
