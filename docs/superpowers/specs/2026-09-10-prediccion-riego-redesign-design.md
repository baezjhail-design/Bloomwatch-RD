# Rediseño — Pantalla "Predicción & riego" (Fase D, implementación)

Fecha: 2026-09-10
Estado: aprobado (diseño). Pendiente: plan de implementación.

## 1. Contexto y objetivo

La pantalla `/prediccion` en producción tiene 3 paneles (forecast de humedad
6/12/24 h, ranking de riesgo a 48 h, calendario de riego externo). El mockup
Fase D (`docs/superpowers/mockups/2026-09-10-prediccion-riego.html`) diseñó una
pantalla "Predicciones" con control de horizonte, hero con banda de
incertidumbre, comparación con/sin recomendación, timeline fenológico, historial
de precisión del modelo, tarjeta unificada de anomalía, y heatmap de confianza —
pero nunca se implementó en React.

Objetivo: implementar esa pantalla "Predicciones" con las mejoras A–G del pedido
del 2026-09-10: cumplir la promesa central de "predecir cómo va a estar el
cultivo en el plazo que el usuario elige", con diseño bento intencional y
animación obligatoria.

Alcance de este pase: **solo la pantalla "Predicciones" (Partes A–G)**. La
pantalla hermana "Riesgos" del mockup queda fuera.

## 2. No-objetivos y restricciones

- **No se cambia el motor predictivo.** `backend/app/ml/forecast.py` y
  `backend/app/ml/risk.py` no se tocan en su lógica de ajuste (los `Ridge`, las
  features, los sigmas). Solo se agregan *callers* nuevos que evalúan los ajustes
  existentes a más horizontes y con/sin un input de riego inyectado.
- Toda cifra proyectada se muestra **siempre** con su banda o su confianza. El
  hero nunca muestra un punto lejano (60/90 d) con la misma certeza visual que
  uno cercano (7 d).
- No se rompe la lógica de datos existente: `score_salud`, GDD, NDVI y el
  contrato de la Fase 5 (`PrediccionZona`, `PrediccionPredio`) se conservan.
- Responsive: bajo `lg` el grid colapsa a 1 columna; el hero conserva banda +
  ambas curvas; el control de horizonte permanece sticky.
- `prefers-reduced-motion`: respetado vía el CSS global ya presente en
  `index.css` y `useReducedMotion()` de framer-motion.

## 3. Arquitectura — visión general

```
Barra de control (Parte A)         ── horizonte (7|30|60|90 d) + zona (global)
        │  estado en PredictionPage
        ▼
┌─────────────────────────────────────────────────────────────┐
│ Grid bento 12-col                                            │
│ ┌───────────────── HERO (8×2) ─────────────┐ ┌── Yield 4 ──┐ │
│ │ ProjectionHeroCard (B + C)               │ │             │ │
│ └──────────────────────────────────────────┘ └─────────────┘ │
│ ┌── PhenologyTimeline 7 ──┐ ┌── ModelPrecision 5 ──────────┐ │
│ ┌── AnomalyExplainer 7 ───┐ ┌── RiskTrajectory 5 ──────────┐ │
│ ┌──────────── ConfidenceHeatmap 12 ────────────────────────┐ │
└─────────────────────────────────────────────────────────────┘
```

Todas las tarjetas leen la **misma** zona (criterio único) y el hero + tarjetas
dependientes de rango leen el **mismo** horizonte.

## 4. Backend

### 4.1 `CropProfile.fenologia` (bloque de datos, no motor)

En `backend/app/services/crop_profiles.py`, añadir a `CropProfile` un submodelo
`FenologiaCultivo`:

```python
class EtapaFenologica(BaseModel):
    nombre: Literal["trasplante", "floracion", "maduracion", "cosecha"]
    gdd_objetivo: float = Field(ge=0.0)   # GDD acumulados para alcanzar la etapa

class FenologiaCultivo(BaseModel):
    base_c: float = Field(gt=0.0)         # temperatura base para el cálculo GDD
    etapas: list[EtapaFenologica]         # ordenadas, gdd_objetivo creciente
```

- Se completan los 5 cultivos + `_default`. Tabaco: `base_c=10.0`,
  trasplante 0 GDD, floración ~600 GDD, maduración ~1050 GDD, cosecha ~1400 GDD
  (valores de extensión agronómica para tabaco cigarro del Cibao; ajustables como
  el resto del archivo).
- `_ranges_are_ordered` gana una validación: `gdd_objetivo` estrictamente
  creciente por etapa.
- `EDITABLE_FIELDS` **no** incorpora los campos de fenología (no editables desde
  Automatización en este pase).

### 4.2 Módulo `backend/app/ml/fenologia.py` (agronomía determinista)

```python
def gdd_diario(temp_media_c: float, base_c: float) -> float:
    return max(0.0, temp_media_c - base_c)

def acumular_gdd(lecturas_diarias: list[LecturaRemota], base_c: float,
                 desde: datetime) -> float: ...

def proyectar_etapas(gdd_acumulado: float, tasa_gdd_dia: float,
                     sigma_gdd_dia: float, fenologia: FenologiaCultivo,
                     dia_actual: int) -> list[HitoProyectado]: ...
```

- `tasa_gdd_dia` = media de `gdd_diario` de las últimas ~10 lecturas.
- `sigma_gdd_dia` = desvío estándar de esas mismas; el rango de cada hito es
  `dia_estimado ± ceil(1.96 · sigma_gdd_dia / max(tasa, ε) · factor)`, acotado.
- Fecha de trasplante en demo: se asume `WORLD_EPOCH` como día 0 de ciclo para
  la zona (determinista). En producción vendría de un registro de siembra; se
  deja un TODO explícito y un parámetro `trasplante_dia` con default demo.
- Sin ML. Función pura de sus entradas.

### 4.3 Módulo `backend/app/ml/proyeccion.py` (extensión de horizonte, mismo fit)

```python
def proyectar_score_diario(
    lecturas, eventos, profile, now, horizonte_dias: int,
    riego_extra: list[EventoOperativo] | None = None,
) -> list[Interval]:
    """Serie diaria 1..N de score_salud usando el MISMO ajuste Ridge que
    forecast.forecast_score (fit sobre historial de score recomputado).
    Evalúa el modelo en cada día; banda con la fórmula existente
    4.0 + 1.96·σ·√días. `riego_extra` se antepone a `eventos` para el
    escenario 'con recomendación'."""
```

- Reutiliza la maquinaria de `forecast.forecast_score` refactorizando su cuerpo
  para exponer el `(model, sigma, t0, serie)` ya calculado, sin cambiar números.
  `forecast_score` pasa a ser un wrapper delgado que pide los horizontes 3d/7d a
  la misma función. **Verificación**: los tests existentes de `forecast_score`
  siguen verdes sin cambios de valores.
- Escenario `sin_intervencion`: `riego_extra=None` (solo eventos históricos).
- Escenario `con_recomendacion`: `riego_extra` = eventos sintéticos construidos
  desde `parametros` de la recomendación activa de la zona
  (`recommendation_service.build_recommendation`), materializados como
  `EventoOperativo(tipo="riego", dosis_l_m2=..., timestamp=now + ventana)` y, si
  la ventana es recurrente ("cada 4 h"), repetidos hasta cubrir un patrón
  razonable dentro del horizonte.

### 4.4 Endpoints nuevos en `backend/app/api/inteligencia.py`

Los 3: `GET`, solo lectura, `clock.now()`, `predio_id: str = Query("demo-predio")`,
404 `PredioNotFound` / `ZonaNotFound`.

| Ruta | Response model | Notas |
|---|---|---|
| `/api/zonas/{codigo}/proyeccion` | `ProyeccionZona` | query `horizonte_dias: int = Query(30, ge=1, le=120)` — sirve 7/30/60/90 y cualquier valor intermedio. |
| `/api/zonas/{codigo}/fenologia` | `FenologiaZona` | — |
| `/api/zonas/{codigo}/precision-historica` | `PrecisionHistorica` | query `dias: int = Query(14, ge=3, le=60)` |

### 4.5 Modelos nuevos en `backend/app/models/prediccion.py`

```python
class PuntoProyeccion(BaseModel):
    dia: int                       # 1..N desde hoy
    fecha: date
    valor: float
    minimo: float
    maximo: float
    confianza: float = Field(ge=0.0, le=1.0)

class HitoProyeccion(BaseModel):
    nombre: str
    dia: int
    fecha: date

class ProyeccionZona(BaseModel):
    zona_codigo: str
    zona_id: str
    generado_en: datetime
    horizonte_dias: int
    metrica: Literal["score_salud"]           # fijo en este pase
    con_recomendacion: list[PuntoProyeccion]
    sin_intervencion: list[PuntoProyeccion]
    diferencia_proyectada: float              # con - sin, al día horizonte
    hitos: list[HitoProyeccion]               # los que caen dentro de la ventana

class HitoFenologico(BaseModel):
    nombre: Literal["trasplante", "floracion", "maduracion", "cosecha"]
    dia_estimado: int
    dia_min: int
    dia_max: int
    fecha_estimada: date
    alcanzado: bool

class FenologiaZona(BaseModel):
    zona_codigo: str
    generado_en: datetime
    cultivo: str
    base_c: float
    gdd_acumulado: float
    gdd_por_dia_reciente: float
    hitos: list[HitoFenologico]

class PuntoPrecision(BaseModel):
    fecha: date
    predicho: float
    real: float
    error_abs: float

class PrecisionHistorica(BaseModel):
    zona_codigo: str
    generado_en: datetime
    horizonte_evaluado_dias: int = 3
    puntos: list[PuntoPrecision]
    error_promedio_pct: float
```

Exportar los nuevos símbolos en `backend/app/models/__init__.py`.

### 4.6 `precision-historica` — mecánica

Para cada día `d` en `[now - dias, now - 3]`:
1. `lecturas_hasta_d` = readings con `timestamp <= d`.
2. `pred` = `proyeccion.proyectar_score_diario(..., horizonte_dias=3)[-1].valor`
   evaluado como-si `now == d`.
3. `real` = `health_service.compute_estado_zona(...).score_salud` recomputado a
   `d + 3` con readings reales hasta `d + 3`.
4. `error_abs = abs(pred - real)`.
`error_promedio_pct` = media de `error_abs` (score es 0–100, así que ya es %).

Honesto en modo demo porque las lecturas pasadas son verdad determinista
(`DemoRemoteProvider` es función pura). Fuera de demo, depende de que haya
historial almacenado; se documenta la limitación en el docstring.

### 4.7 Tests backend (`backend/tests/test_prediccion.py`, ampliación)

- `proyeccion`: determinismo (dos llamadas → idéntico); la banda
  (`maximo - minimo`) es **no decreciente** con el día; `con_recomendacion` no es
  idéntica a `sin_intervencion` cuando hay recomendación de riego;
  `diferencia_proyectada` tiene el signo esperado (riego ⇒ ≥ 0) en una zona seca
  del demo (`C2`); `len(con_recomendacion) == horizonte_dias`.
- `fenologia`: hitos ordenados por `dia_estimado`; `dia_min <= dia_estimado <=
  dia_max`; `alcanzado` coherente con `gdd_acumulado`; determinismo.
- `precision-historica`: `len(puntos) == dias - 3`; `error_abs >= 0`;
  `0 <= error_promedio_pct <= 100`; determinismo.
- 404 para zona/predio inexistente en las 3 rutas.
- **Regresión**: `test_prediccion.py` y `test_inteligencia.py` existentes verdes
  sin cambios de valores (prueba de que el refactor de `forecast_score` no movió
  nada).

## 5. Frontend

### 5.1 Capa de datos

Tipos nuevos en `frontend/src/lib/types.ts` (espejo de 4.5):
`PuntoProyeccion`, `HitoProyeccion`, `ProyeccionZona`, `HitoFenologico`,
`FenologiaZona`, `PuntoPrecision`, `PrecisionHistorica`.

Hooks nuevos en `frontend/src/hooks/usePrediccion.ts` (se conservan
`usePrediccionPredio`, `usePrediccionZona`):

```ts
useProyeccionZona(codigo: string | null, horizonteDias: number)
useFenologiaZona(codigo: string | null)
usePrecisionHistorica(codigo: string | null, dias = 14)
```

`queryKey` incluye `codigo` + `horizonteDias` donde aplique; `enabled: codigo != null`.

### 5.2 Modelo de estado (Parte A — criterio único)

En `PredictionPage.tsx`:
- `const [zona, setZona] = useState<string | null>(null)` — default:
  `ranking_riesgo_48h[0]?.zona_codigo` cuando llega el predio.
- `const [horizonte, setHorizonte] = useState<7 | 30 | 60 | 90>(30)`.
- **Ninguna** tarjeta tiene su propio selector de zona. `RiskTrajectoryCard` al
  hacer clic en una fila llama `setZona`.
- La barra `HorizonControl` es `position: sticky; top: 0` dentro del contenedor
  scrolleable de la pantalla; segmented control para el horizonte (7/30/60/90) +
  `<select>` de zona con las zonas del ranking.
- Decisión: **segmented control**, no slider — encaja con la estética de
  instrumento, mapea a los horizontes discretos, evita fetch con debounce.
- Métrica del hero: **`score_salud`** (no NDVI) — es lo que `forecast_score`
  produce con banda; NDVI no tiene forecast en el motor.

### 5.3 Componentes (todos en `frontend/src/features/prediction/`)

Primitivas nuevas:
- `HorizonControl.tsx` — barra sticky (segmented horizonte + `<select>` zona).
- `useCountUp.ts` — anima un número 0→valor al montar; respeta reduced-motion
  (si reduce, setea el valor final directo).
- `chartMotion.ts` — helpers Chart.js: opciones de animación de "dibujo
  progresivo" de línea (`animations: { x: {...}, y: {...} }` con easing del token)
  + helper para el fade-in de tooltip (`animation.duration: 160`).

Tarjetas (grid `repeat(12, minmax(0,1fr))`, `gap` del sistema):

| # | Componente | Span (lg) | Contenido | Datos |
|---|---|---|---|---|
| 1 | `ProjectionHeroCard.tsx` | `col-span-8 row-span-2` | Partes B+C. `Line` Chart.js: `con_recomendacion` (sólida, `--accent`), `sin_intervencion` (discontinua, `--ink-3`), banda `min`/`max` con `fill` y opacidad que sube con `x`. Área entre curvas sombreada. Stat count-up grande: `+{diferencia} pts a {horizonte} días siguiendo la recomendación`. Marcadores verticales (plugin inline) por cada `hito`. Blob orgánico SVG difuso de fondo (`--accent-soft`). Línea con dibujo progresivo al montar y al cambiar `horizonte` (key en el `<Line>` para forzar remonte + animación). | `useProyeccionZona(zona, horizonte)` |
| 2 | `YieldEstimateCard.tsx` | `col-span-4` | "Cosecha estimada" — proxy de rendimiento derivado del `valor` de score en el hito `cosecha` (mapa lineal score→rango t/ha del cultivo, documentado como estimación). Count-up. Chip "▮ Modelo". | `useProyeccionZona` + `useFenologiaZona` |
| 3 | `PhenologyTimelineCard.tsx` | `col-span-7` | Parte D. Timeline SVG horizontal: `Trasplante (día 0)` → `Hoy` (punto con glow pulsante, `@keyframes sigpulse` ya existe) → `Floración` → `Maduración` → `Cosecha`. Cada hito futuro con rango `día {min}–{max}`. Debajo, texto de apoyo: `GDD acumulados {n} · base {base_c}°C`. | `useFenologiaZona(zona)` |
| 4 | `ModelPrecisionCard.tsx` | `col-span-5` | Parte E. `Line` Chart.js: `predicho` vs `real` últimos N días. Stat: `error promedio: {error_promedio_pct}%`. Sin jerga estadística. | `usePrecisionHistorica(zona, 14)` |
| 5 | `AnomalyExplainerCard.tsx` | `col-span-7` | Parte F. Fusiona las tarjetas 4 (anomalías) y 7 (factores) del mockup. Sección superior "qué": la anomalía detectada para la zona = el/los `factores` de `EstadoZona` que empujan el score abajo (campo ya presente en el detalle SCADA de la zona), más la desviación vs. el rango óptimo del cultivo. Sección inferior "por qué": lista de los 4 factores (`ndvi`, `humedad`, `estres_termico`, `dias_sin_riego`) con barras de peso relativas leídas de `pesos` del crop-profile. **Sin backend nuevo**: los pesos se codifican en el frontend como constante espejo de `ScoreWeights` por cultivo (el cultivo del predio es `tabaco`); si más adelante se quiere dinámico, se expone un `GET /api/cultivos/{cultivo}/perfil` (fuera de este pase). | `useZonaDetalle(zona)` (hook SCADA existente: estado + factores) |
| 6 | `RiskTrajectoryCard.tsx` | `col-span-5` | Ranking de zonas por tendencia (probabilidad 48 h + delta reciente). Reusa la lógica de `RiskRanking` reestilizada. Clic en fila → `setZona`. | `usePrediccionPredio()` |
| 7 | `ConfidenceHeatmapCard.tsx` | `col-span-12` | Parte G.3. Una franja de **gradiente continuo** por zona (confianza 0→1 mapeada a rampa `--panel-2`→`--accent`), con etiqueta y valor. Explícitamente distinta de los bloques sólidos del Mapa SCADA. | `usePrediccionPredio()` (confianza por fila) |

Se retiran de esta pantalla: `MoistureForecastChart.tsx` (se elimina),
`IrrigationCalendar.tsx` (se elimina de esta pantalla — pertenece a "Riesgos",
que no es de este pase; se deja el archivo pero se desconecta de
`PredictionPage`), `RiskRanking.tsx` (se absorbe en `RiskTrajectoryCard` y se
elimina). `PredictionPage.tsx` se reescribe como orquestador bento.

`frontend/src/app/nav.ts`: actualizar el `blurb` de `/prediccion` a algo como
"Proyección de salud a 7–90 días, hitos del cultivo y precisión del modelo".

### 5.4 Animación (framer-motion — obligatorio, Parte G.4)

- Grid de tarjetas: `motion.div` contenedor con `variants` + `staggerChildren:
  0.05`; cada tarjeta `initial={{opacity:0, y:12}} animate={{opacity:1, y:0}}`.
  Solo en el primer montaje (no en cada refetch).
- Curvas de proyección: dibujo progresivo al montar y al cambiar horizonte
  (Chart.js `animations` + `key={horizonte}` en el `<Line>`).
- Números grandes (`diferencia`, cosecha, error): `useCountUp` al montar.
- Punto "Hoy" del timeline: pulso continuo sutil (`animation: sigpulse ...`).
- Cambio de horizonte: banda re-dibuja con transición (via remonte animado), no
  salto.
- Hover en curva: tooltip con `animation.duration: 160` (fade-in).
- Todo bajo `useReducedMotion()`; con reduce, entradas instantáneas y sin pulso.

### 5.5 Rediseño visual (Parte G — se invoca la skill `frontend-design`; `impeccable` para el pase de revisión)

- **Layout**: grid bento 12-col; hero `8×2`; el resto en tamaños variados. Se
  abandona la grilla uniforme (criterio de aceptación 5).
- **Jerarquía tipográfica**: readouts principales a ~40–48px `.mono` tabular;
  texto de apoyo a 11px `text-ink-3`. El gráfico del hero ocupa el espacio que
  merece (mín. ~360px de alto en desktop).
- **Confianza** (tarjeta 7): gradiente continuo, no bloques (criterio 3, G.3).
- **Profundidad**: hero con `--shadow-pop` y leve `scale`, "flota" sobre el
  resto; capas de sombra/blur sutiles.
- **Micro-interacciones**: cada fila/segmento clickeable con `hover:scale-[1.01]`
  + transición de color con `var(--ease)`; no solo `cursor: pointer`.
- **Forma orgánica**: un blob asimétrico difuso detrás del gráfico del hero
  (SVG con `filter: blur`), tinte `--accent-soft`. No todo rectángulos idénticos.
- **Tratamiento editorial**: la comparación con/sin recomendación (dentro del
  hero) con más aire y el stat de diferencia sobredimensionado — es el argumento
  de venta.
- Paleta: se usan los design tokens existentes (`index.css`) con más contraste e
  intención entre secciones; no pasteles planos uniformes.

## 6. Flujo de datos

```
PredictionPage
  ├─ usePrediccionPredio()  ──► ranking (zona default, RiskTrajectory, Confidence)
  ├─ estado: zona, horizonte
  ├─ HorizonControl(zona, horizonte, setZona, setHorizonte)
  └─ Grid
       ├─ ProjectionHeroCard   ◄─ useProyeccionZona(zona, horizonte)
       ├─ YieldEstimateCard    ◄─ useProyeccionZona + useFenologiaZona
       ├─ PhenologyTimelineCard◄─ useFenologiaZona(zona)
       ├─ ModelPrecisionCard   ◄─ usePrecisionHistorica(zona)
       ├─ AnomalyExplainerCard ◄─ useZonaDetalle(zona) (estado + factores)
       ├─ RiskTrajectoryCard   ◄─ ranking (setZona en clic)
       └─ ConfidenceHeatmapCard◄─ ranking
```

## 7. Manejo de errores

- Cada tarjeta envuelve su cuerpo en `QueryState` (`isLoading` / `error` /
  `isEmpty`), patrón ya usado en el resto de la app.
- Si `zona == null` (predio aún cargando), las tarjetas dependientes muestran su
  estado de carga; `HorizonControl` deshabilita el `<select>`.
- Backend 404 → `QueryState` muestra el error; no rompe el resto del grid.
- Horizonte fuera de rango → el server ya lo acota con `Query(ge=1, le=120)`.

## 8. Criterios de aceptación → dónde se cumplen

| # | Criterio | Cumplido por |
|---|---|---|
| 1 | Selector de horizonte funcional que re-dibuja la proyección con transición animada | `HorizonControl` + `key={horizonte}` en `<Line>` del hero (§5.2, §5.4) |
| 2 | Hero muestra ambas curvas (con/sin) con diferencia numérica destacada | `ProjectionHeroCard` + `diferencia_proyectada` count-up (§5.3 fila 1) |
| 3 | Timeline de hitos fenológicos y gráfico de precisión histórica | `PhenologyTimelineCard`, `ModelPrecisionCard` (§5.3 filas 3–4) |
| 4 | Anomalías y factores en una sola tarjeta unificada | `AnomalyExplainerCard` (§5.3 fila 5) |
| 5 | Ninguna tarjeta idéntica en tamaño/jerarquía; layout bento intencional | Grid 12-col con spans variados (§5.3, §5.5) |
| 6 | Toda transición de datos animada; ninguna aparición instantánea | §5.4 (stagger, dibujo progresivo, count-up, pulso, fade-in tooltip) |

## 9. Secuencia de implementación (para el plan)

1. Backend: `CropProfile.fenologia` + datos de 5 cultivos + validación de orden.
2. Backend: `ml/fenologia.py` (GDD) + `ml/proyeccion.py` (extensión de horizonte,
   refactor de `forecast_score` a wrapper) + tests de regresión verdes.
3. Backend: modelos nuevos en `models/prediccion.py` + export.
4. Backend: 3 endpoints en `inteligencia.py` + tests (`test_prediccion.py`).
5. Frontend: tipos en `lib/types.ts` + hooks en `usePrediccion.ts`.
6. Frontend: primitivas (`HorizonControl`, `useCountUp`, `chartMotion`).
7. Frontend: tarjetas 1→7, hero primero. Cada una con `QueryState`.
8. Frontend: `PredictionPage.tsx` orquestador bento + stagger; `nav.ts` blurb;
   eliminar `MoistureForecastChart` / `RiskRanking`, desconectar
   `IrrigationCalendar`.
9. Pase `frontend-design`: blob orgánico, profundidad, micro-interacciones,
   jerarquía tipográfica, tratamiento editorial del hero.
10. Verificación: `pytest` backend; `tsc --noEmit` + `oxlint` frontend;
    `frontend/scripts/shoot.mjs` extendido para capturar `/prediccion` desktop +
    móvil; repaso explícito de los 6 criterios de aceptación.

## 10. Riesgos y decisiones abiertas

- **Refactor de `forecast_score`**: el riesgo es mover valores sin querer. Mitiga:
  los tests existentes deben pasar sin tocar sus asserts; si cambian, se para y
  se revisa.
- **Fecha de trasplante en producción**: no hay registro de siembra. En demo se
  usa `WORLD_EPOCH`. Se deja parámetro + TODO; no bloquea el pase.
- **Proxy de rendimiento (YieldEstimateCard)**: es una estimación derivada del
  score, no una predicción de rendimiento real. Se etiqueta como tal en la UI.
- **`precision-historica` fuera de demo**: requiere historial persistido; se
  documenta la limitación, no se resuelve en este pase.
- **Costo de 3 fetches por cambio de zona**: aceptable (TanStack Query cachea por
  `queryKey`); si molesta, se puede unificar en un endpoint `/prediccion-full`
  más adelante (no en este pase).

## 11. Verificación (recorrido de cierre)

Rama `feat/prediccion-riego-redesign`. Estado al cierre de este pase:

- **Backend**: `.venv/Scripts/pytest` → **157 passed**. La suite de regresión
  (`test_analysis`, `test_inteligencia`, `test_ml_seam`, `test_configuracion`,
  `test_automatizacion`) pasa sin cambios en sus asserts → el refactor de
  `forecast_score` a wrapper no movió ningún número.
- **Frontend**: `npx tsc --noEmit` → 0. `npx oxlint src` → 0. `npm run build`
  (`tsc -b && vite build`) → OK; `frontend/dist` regenerado, `.build-stamp`
  reescrito.
- **Extremo a extremo**: `uvicorn app.main:app` sirviendo el `dist` compilado en
  `:8000`; `/prediccion` renderiza las 7 tarjetas contra datos reales del demo
  (capturas en `docs/screenshots/prediccion-{desktop,mobile}.png`).

### Criterios de aceptación

| # | Criterio | Verificado |
|---|---|---|
| 1 | Selector de horizonte que re-dibuja la proyección con transición | ✅ `HorizonControl` + `key={horizonte}` remonta el `<Line>` del hero con animación; el fetch cambia por `queryKey`. |
| 2 | Hero con ambas curvas y diferencia numérica destacada | ✅ curva sólida + punteada, área intermedia sombreada, readout `+9.8 pts` con count-up. |
| 3 | Timeline fenológico + precisión histórica | ✅ `PhenologyTimelineCard` ("Hoy" con pulso, rangos por hito) + `ModelPrecisionCard` (predicho-vs-real + `27% error medio`). |
| 4 | Anomalías y factores en una sola tarjeta | ✅ `AnomalyExplainerCard`: "qué" (estado + lecturas + factores) sobre "por qué" (pesos). |
| 5 | Bento intencional, ninguna tarjeta igual | ✅ grid 12-col: hero full-width, luego pares 4/8, 7/5, 5/7. |
| 6 | Toda transición animada, nada instantáneo | ✅ stagger de entrada, dibujo progresivo de curvas, count-up, pulso "Hoy", tooltip fade-in 160 ms; todo bajo `useReducedMotion()`. |

### Pendiente fuera de este pase

- Push a GitHub (requiere OK explícito de Jhail).
- `/api/cultivos/{cultivo}/perfil` si se quiere que los pesos de la tarjeta de
  anomalía sean dinámicos por cultivo (hoy son constante espejo de `tabaco`).
- Fecha de trasplante real por zona cuando la DB la lleve (hoy anclada a
  `_TRASPLANTE_HACE_DIAS = 46` en demo).
