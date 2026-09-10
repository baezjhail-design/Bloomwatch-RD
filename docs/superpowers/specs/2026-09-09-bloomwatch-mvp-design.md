# Bloom Watch RD — Diseño para el MVP (rediseño satelital + Predicción/Riego v2 + arranque de escritorio)

**Fecha:** 2026-09-09
**Autor:** baezjhail@gmail.com (Jhail) + Claude
**Estado:** aprobado el alcance y el orden de fases; pendiente de revisión del spec antes de `writing-plans`.

Este documento lo leen desarrolladores y gente de negocio. Sigue las reglas de
`CLAUDE.MD` y `PRODUCT.md`: backend Python 3.11+/FastAPI, lógica en `services/`
(+ `ml/`), modelos Pydantic, toda fuente externa detrás de una interfaz
`Protocol/ABC`, la IA **recomienda y nunca ejecuta**, la capa predictiva nunca
devuelve un número pelado (siempre intervalo + confianza), sin secretos en el
código, cada fase cierra con sus tests en verde, y **ninguna pantalla se
entrega vacía o con placeholder**.

---

## 1. Objetivo

Dejar el producto listo para el MVP con aspectos clave funcionando de verdad:

1. **`python main.py` abre una ventana de aplicación** (no el navegador) y
   **sirve siempre la versión más reciente del frontend**.
2. **Distinguir sin ambigüedad qué dato es real y qué es sintético** en toda la
   UI, y cablear proveedores reales (Sentinel-2 para NDVI, Open-Meteo para clima
   horario, NASA GIBS para la capa visual casi-real-time).
3. **Zona satelital** (`/mapa`): barra lateral de herramientas con lápiz de
   polígono, selector de rectángulo, búsqueda por coordenadas y 6 herramientas
   más; al dibujar o seleccionar, lectura real y de tiempo casi real de esa
   geometría, con un aviso inferior fijo que declara el origen satelital.
4. **`Predicción & riego`** reescrito en dos pestañas — `Predicciones` y `Riego`
   — con los 14 apartados nuevos de la lista del negocio.
5. **Movimiento y pulido**: animaciones y transiciones en las 9 pantallas,
   respetando `prefers-reduced-motion`; pase de `impeccable` + `frontend-design`.

## 2. Decisiones tomadas

| Tema | Decisión |
|---|---|
| Datos | Se conserva la finca demo, **etiquetada** en la UI (banner de pantalla + sello de origen por métrica). En paralelo se cablean proveedores reales detrás de las interfaces existentes. `seed_demo` solo actúa con `DEMO_MODE=true`. |
| NDVI / índices de vegetación | **Sentinel-2** vía Copernicus Data Space (gratis). Revisita real ~5 días → cada valor se muestra con "capturado hace N días". |
| Clima "tiempo real" | **Open-Meteo** (gratis, sin API key): temperatura, humedad, precipitación y ET₀ horaria. Refresco ~cada hora. `NASA_POWER` como alternativa. |
| Capa visual casi-real-time | **NASA GIBS** (VIIRS/MODIS), latencia ~3 h, mosaico diario, solo capa de tiles en el mapa. |
| Ventana de escritorio | **pywebview** (WebView2 de Edge, ya presente en Windows 11). uvicorn en un thread; la ventana en el hilo principal. `OPEN_BROWSER` se mantiene como fallback headless/Docker. |
| Build del frontend | `main.py` recompila `frontend/dist` cuando está desactualizado respecto a `frontend/src/`, con un flag `FORCE_REBUILD` para forzarlo. |
| Orden de fases | **A → B → C → D → E → F**. Cada una cierra con sus tests en verde. |
| 2ª pestaña de Predicción | Se llama **`Riego`** (la lista detallada del negocio la titula así y todo su contenido es riego). Las alertas de riesgo de crecimiento viven en `Predicciones`. |
| Git | `Bloomwatch-RD-main/` no es un repo git ahora mismo. Los commits que describe `CLAUDE.MD` quedan en pausa hasta un `git init`/clone. El spec y el código se escriben igual. |

## 3. Fases

| Fase | Contenido | Depende de |
|---|---|---|
| **A — Arranque** | `main.py`: ventana pywebview + recompilación de `dist` desactualizado. | — |
| **B — Verdad de los datos** | Sello de origen por métrica + banner de demo; proveedores reales Sentinel-2 / Open-Meteo / GIBS detrás de las interfaces; `seed_demo` sólo con `DEMO_MODE`. | A |
| **C — Barra satelital** | Sidebar de herramientas en `/mapa` (9 herramientas) + lectura real de la geometría seleccionada + franja inferior de origen. | B |
| **D — Predicción & riego v2** | Dos pestañas; backend nuevo (GDD/fenología, rendimiento, balance hídrico/ET, pronóstico de lluvia); los 14 apartados. | B |
| **E — Movimiento y pulido** | `framer-motion` + transiciones en las 9 pantallas; pase `impeccable` + `frontend-design`; agentes en paralelo para pantallas independientes. | C, D |
| **F — Cierre MVP** | `pytest` completo verde, E2E Playwright, screenshots, barrido de rutas sin placeholder. | todas |

---

## 4. Fase A — Arranque (detalle implementable)

### 4.1 Problema

- `ensure_frontend_build()` en `main.py` hace `return` apenas existe
  `frontend/dist/index.html`; **nunca recompila**. `frontend/dist` está
  versionado, así que los cambios en `frontend/src/` no se ven.
- `open_browser_when_ready()` usa `webbrowser.open()` — abre el navegador del
  sistema, no una ventana de aplicación.

### 4.2 Diseño

**Recompilación por obsolescencia.** Extraer a funciones puras y testeables en
un módulo nuevo `backend/app/core/frontend_build.py`:

- `dist_is_stale(frontend_dir: Path) -> bool`: compara una huella del árbol
  fuente (ruta relativa + tamaño + **content hash** de `src/**`, `public/**`,
  `package.json`, `package-lock.json`, `vite.config.ts`, `index.html`,
  `tsconfig*.json`, config de Tailwind) contra la huella guardada en
  `frontend/dist/.build-stamp`. Se usa el hash del contenido, no el mtime: git
  no preserva mtimes y `frontend/dist` se versiona a propósito, así que un clon
  limpio no debe parecer obsoleto. `True` si el stamp falta o no coincide.
- `write_build_stamp(frontend_dir: Path) -> None`: escribe la huella actual tras
  un build correcto.
- `ensure_frontend_build()` en `main.py` pasa a: si `INDEX_HTML` falta **o**
  `dist_is_stale()` **o** `FORCE_REBUILD=true` → `npm ci` (si no hay
  `node_modules`) + `npm run build` + `write_build_stamp()`. Si no, ruta rápida.
- Si hace falta recompilar y no hay `npm`: si ya existe `dist/index.html`, se
  sirve ese build con un aviso de que puede estar desactualizado (el clon limpio
  tiene que arrancar aunque no haya Node). `_die()` solo cuando no hay nada que
  servir (falta `index.html`).

**Ventana de escritorio con pywebview.**

- Añadir `pywebview` a `backend/requirements.txt`.
- Nuevo `APP_WINDOW: bool = True` en `backend/app/core/config.py` y en
  `.env.example` con comentario. Selección de UI en `main.py`:
  1. `APP_WINDOW=true` (default) → ventana pywebview.
  2. `APP_WINDOW=false` y `OPEN_BROWSER=true` → abre el navegador (comportamiento
     actual).
  3. ambos `false` → headless (Docker / CI).
- Reordenar la orquestación de `main()`:
  - uvicorn deja de correr en el hilo principal. Se usa
    `uvicorn.Server(uvicorn.Config(app, host, port, log_level="info"))` y
    `server.run()` dentro de un thread daemon; se espera a `server.started`.
  - El hilo principal llama `webview.create_window("Bloom Watch RD", app_url,
    width=1440, height=900, min_size=(1024, 720))` y `webview.start()` (bloquea
    hasta que se cierra la ventana; en Windows/macOS **debe** ser el hilo
    principal).
  - Al cerrarse la ventana → `server.should_exit = True`, `join` del thread de
    uvicorn (timeout), `stop_event.set()` + `join` del simulador (igual que hoy).
  - `KeyboardInterrupt` (Ctrl+C en la consola) → mismo apagado limpio.
  - Si `webview.start()` lanza (falta el runtime de WebView2, entorno sin
    display) → log accionable y **fallback automático a `webbrowser.open()`**;
    el servidor sigue vivo.
- `RUN_SIMULATOR`, `DEMO_MODE`, `DEMO_FREEZE_CLOCK`, siembra y health-check
  quedan igual.

### 4.3 Archivos

| Archivo | Cambio |
|---|---|
| `backend/app/core/frontend_build.py` | **nuevo** — `dist_is_stale`, `write_build_stamp`, huella del árbol fuente. |
| `main.py` | `ensure_frontend_build()` usa las funciones nuevas; `main()` reordenado; `run_desktop_window()` nuevo; `open_browser_when_ready()` se conserva para el fallback. |
| `backend/app/core/config.py` | `APP_WINDOW: bool = True`. |
| `backend/requirements.txt` | `+ pywebview`. |
| `.env.example` | documentar `APP_WINDOW` y `FORCE_REBUILD`. |
| `backend/tests/test_frontend_build.py` | **nuevo** — `dist_is_stale` detecta stamp ausente, stamp desfasado y árbol sin cambios; `write_build_stamp` es idempotente. |
| `backend/tests/test_launcher.py` | **nuevo** — `APP_WINDOW` default `True`; selección de modo UI (window/browser/headless) con `webview` y `webbrowser` mockeados; el fallback se dispara cuando `webview.start` lanza. |

### 4.4 Fuera de alcance en A

Ejecutable `.exe` / `pythonw` sin consola, icono de la ventana, empaquetado con
PyInstaller. Se anota como trabajo futuro.

### 4.5 Verificación

- `backend/.venv/Scripts/pytest tests/test_frontend_build.py tests/test_launcher.py` verde.
- Manual (lo prueba Jhail, es visual): tocar un archivo en `frontend/src/`,
  correr `python main.py`, confirmar que recompila y que abre en una ventana de
  aplicación, no en el navegador. Ctrl+C y cierre de ventana apagan sin dejar
  procesos.

---

## 5. Fase B — Verdad de los datos (diseño)

### 5.1 Sello de origen

Modelo Pydantic nuevo `MetaOrigen` en `backend/app/models/origen.py`:

```
fuente:        Literal["satelite", "sensor", "clima", "sintetico", "externo"]
detalle:       str            # "Sentinel-2 (Copernicus)", "Open-Meteo", "simulador ESP32", …
capturado_en:  datetime | None
confianza:     float | None   # 0–1 cuando aplica
```

Cada respuesta que hoy lleva valores medidos (lectura de zona, ambiente de
terreno, KPIs, forecast) gana un campo `origen: MetaOrigen` (o una lista cuando
fusiona varias fuentes). El flag suelto `sintetico: bool` que ya existe en
`AmbienteTerreno` / `ZonaVerde` se mantiene y se completa con `origen`.

### 5.2 UI

- `frontend/src/components/ui/OriginTag.tsx` — chip pequeño: `● Satélite ·
  hace 3 d`, `● Sintético` (ámbar), `● Sensor · hace 6 min`. Color + forma +
  texto (nunca color solo — regla de accesibilidad de `PRODUCT.md`).
- `frontend/src/components/shell/DemoBanner.tsx` — banda superior desestimable en
  `AppShell` cuando `DEMO_MODE` o cuando la pantalla tiene algún dato sintético:
  *"Datos de demostración — finca sintética Villa González. Conectá un proveedor
  para ver datos reales."*
- Cada tarjeta/panel con métricas monta un `OriginTag` en su cabecera.

### 5.3 Proveedores reales

| Archivo | Rol |
|---|---|
| `backend/app/providers/copernicus.py` | `RemoteDataProvider` real: NDVI/NDWI de Sentinel-2 vía Copernicus Data Space (OAuth client credentials, Statistical/Process API). Reemplaza el stub vacío `sentinel_hub.py` o convive con él. |
| `backend/app/providers/open_meteo.py` | `ClimateDataProvider` **nuevo Protocol** (`get_forecast_hourly`, `get_et0`, `get_precip_next_hours`). Sin API key. |
| `backend/app/providers/gibs.py` | Solo construye URLs de tiles WMTS de GIBS (NDVI, true-color VIIRS). El consumo es en el frontend. |
| `backend/app/providers/factory.py` | `get_remote_data_provider()` devuelve `CopernicusProvider` cuando hay `SENTINEL_HUB_CLIENT_ID/SECRET`, si no `DemoRemoteProvider`. Nuevo `get_climate_data_provider()` → `OpenMeteoProvider` cuando `OPEN_METEO_ENABLED` (default `true`), si no un `DemoClimateProvider` determinista. |

`backend/app/core/config.py` añade: `OPEN_METEO_ENABLED: bool = True`,
`COPERNICUS_TOKEN_URL`, `GIBS_ENABLED: bool = True`. `SENTINEL_HUB_CLIENT_ID/
SECRET` ya existen.

### 5.4 seed_demo

`scripts/seed_demo.py::seed()` hace `no-op` con log claro cuando
`not settings.DEMO_MODE`, salvo `SEED_DEMO_TO_SUPABASE=true` explícito. `main.py`
solo siembra en `DEMO_MODE`.

### 5.5 Verificación

Tests de `MetaOrigen` en las respuestas; `OpenMeteoProvider` con `httpx`
mockeado (nunca red en tests); `factory` elige real vs demo según settings;
`seed()` no siembra fuera de `DEMO_MODE`.

---

## 6. Fase C — Barra lateral de herramientas satelital (`/mapa`)

Estética "glass sobre blueprint". Rail vertical ~48 px pegado al borde
izquierdo del mapa, iconos `lucide`, tooltip a la derecha, herramienta activa
resaltada. Estado en un store `zustand` (`frontend/src/features/cropmap/
useMapTools.ts`) — se activa `zustand`, hoy instalado y sin usar.

### 6.1 Las 9 herramientas

| # | Herramienta | Icono | Qué hace |
|---|---|---|---|
| 1 | **Lápiz / polígono** | `Pencil` | Mapear zonas irregulares vértice a vértice; doble clic o "cerrar" termina. Formaliza el modo dibujo actual. |
| 2 | **Rectángulo** | `Square` | Arrastrar para una parcela rectangular; suelta el polígono de 4 vértices. |
| 3 | **Buscar coordenadas** | `Crosshair` | Popover con campo `lat, lon` (acepta `19.42, -70.78` o decimal separado); "Ir" centra el mapa y deja un pin. |
| 4 | **Medir** | `Ruler` | Distancia y área (turf) sin registrar nada; se borra al desactivar. |
| 5 | **Comparador temporal** | `History` | Slider con las fechas de adquisición Sentinel-2 del bbox (`GET /api/mapa/capturas`); swipe antes/después del NDVI de la zona (overlay con `clip-path`). |
| 6 | **Capas / índices** | `Layers` | Alterna NDVI · NDWI (agua) · color real (GIBS/VIIRS) · térmico. |
| 7 | **Pin de inspección** | `MapPin` | Marca un punto con nota de campo; vive en la sesión (store), listado lateral. |
| 8 | **Exportar** | `Download` | PNG del recorte visible (`html2canvas` sobre el contenedor Leaflet) + CSV de las métricas de la zona seleccionada. |
| 9 | **Mis zonas SCADA** | `Boxes` | Muestra/oculta las zonas ya registradas (`useScada`) como polígonos sobre el satélite. |

### 6.2 Lectura de la geometría seleccionada

Al cerrar un dibujo (1, 2) o tocar una zona/pin, el panel derecho
(`ZoneInsightPanel`, extendido) muestra de **esa geometría**: NDVI, NDWI,
humedad de suelo, temperatura, ET₀ y precipitación próximas 24 h, superficie
(ha), calidad de tierra, fase lunar. Cada valor con su `OriginTag`.

**Franja inferior fija** (`SatelliteSourceBar.tsx`) dentro del panel del mapa:

> `Fuente: Sentinel-2 (Copernicus) · capturado hace 3 d — clima: Open-Meteo, hace 41 min`

Cuando no hay credenciales: `Estimación sintética — sin proveedor satelital
conectado` con chip ámbar. El texto sale de `MetaOrigen`, no está hardcodeado.

### 6.3 Backend

| Endpoint | Estado | Nota |
|---|---|---|
| `POST /api/mapa/ambiente` (ring) | existe (`useComputeAmbiente`) | ahora llama al proveedor real cuando está configurado; si no, sintético con `origen`. |
| `GET /api/mapa/zonas-verdes?bbox=` | existe | añade `origen` a cada zona. |
| `GET /api/mapa/capturas?bbox=` | **nuevo** | fechas de adquisición Sentinel-2 disponibles para el bbox (para la herramienta 5). Demo: lista determinista. |
| `GET /api/mapa/tiles` | **nuevo (config)** | devuelve las plantillas de URL WMTS de GIBS/Sentinel por índice, para que el frontend arme las capas. |

### 6.4 Archivos frontend (nuevos salvo indicado)

`features/cropmap/`: `MapToolbar.tsx`, `useMapTools.ts`, `CoordinateSearch.tsx`,
`MeasureLayer.tsx`, `TimeCompareSlider.tsx`, `LayerSwitcher.tsx`,
`InspectionPins.tsx`, `ExportPanel.tsx`, `ScadaZonesOverlay.tsx`,
`SatelliteSourceBar.tsx`; modificados `CropMap.tsx` (handlers de rectángulo +
polígono; capas GIBS/Sentinel), `CropMapPage.tsx` (layout con rail),
`ZoneInsightPanel.tsx` (NDWI/ET₀/lluvia + `OriginTag`). Dependencia npm nueva:
`html2canvas` (export). `leaflet-draw` opcional; si se evita, los dos modos de
dibujo se hacen con handlers propios de Leaflet (preferido, menos peso).

---

## 7. Fase D — `Predicción & riego` v2 (diseño)

Reemplaza `frontend/src/features/prediction/PredictionPage.tsx`. Cabecera con
tabs `Predicciones` · `Riego` (accesibles: `role="tablist"`, foco y flechas).
Cada apartado es una tarjeta glass con su propio estado de carga, su `OriginTag`
y, cuando es predicción, su intervalo + confianza visibles (regla dura).

### 7.1 Pestaña `Predicciones`

| # | Apartado | Componente | Backend nuevo |
|---|---|---|---|
| 1 | Curva de crecimiento proyectada vs real | `PhenologyCurveCard` | `GET /api/predios/{id}/fenologia` — curva esperada por días desde siembra vs NDVI observado; etiqueta *adelantada / en línea / atrasada*. |
| 2 | Estimación de rendimiento (yield) | `YieldForecastCard` | `GET /api/predios/{id}/rendimiento` — kg o quintales/ha por zona a partir de NDVI acumulado + GDD; intervalo + confianza. |
| 3 | Días para el próximo hito fenológico | `NextMilestoneCard` | `GET /api/zonas/{codigo}/hitos` — floración/maduración/cosecha por GDD acumulados, no fecha de calendario. |
| 4 | Detección de anomalías de crecimiento | `GrowthAnomalyCard` | `GET /api/predios/{id}/anomalias-crecimiento` — alerta cuando el NDVI cae más de lo esperable para la etapa. |
| 5 | Ranking de zonas por trayectoria | `TrajectoryRankingCard` | `GET /api/predios/{id}/trayectoria` — quién mejora y quién empeora en los últimos días, ordenado. |
| 6 | Mapa de confianza del modelo | `ModelConfidenceMap` | `GET /api/predios/{id}/confianza-modelo` — confiabilidad por zona según longitud de historial. |
| 7 | Factores de influencia | `InfluenceFactorsCard` | `GET /api/zonas/{codigo}/factores-influencia` — qué variable pesó más en la predicción de esa zona. |

### 7.2 Pestaña `Riego`

| # | Apartado | Componente | Backend nuevo |
|---|---|---|---|
| 1 | Plan vs ejecutado | `PlanVsActualCard` | `GET /api/predios/{id}/riego/plan-vs-ejecutado` — recomendado vs lo que ejecutó el sistema externo, con el desvío marcado. |
| 2 | Estimador de ahorro de agua | `WaterSavingsCard` | `GET /api/predios/{id}/riego/ahorro-agua` — litros ahorrados/desperdiciados vs patrón histórico. |
| 3 | Balance hídrico por zona | `WaterBalanceCard` | `GET /api/predios/{id}/riego/balance-hidrico` — (riego + lluvia) vs ET del cultivo → déficit/superávit. |
| 4 | Integración con pronóstico de lluvia | `RainAdjustCard` | `GET /api/predios/{id}/riego/pronostico-lluvia` — Open-Meteo; si se espera lluvia, la recomendación se ajusta o pausa (**sugerencia**, no acción). |
| 5 | Cola de priorización 24 h | `PriorityQueueCard` | `GET /api/predios/{id}/riego/cola-24h` — orden de qué zona regar primero hoy. |
| 6 | Simulador "qué pasaría si" | `WhatIfSimulatorCard` | `POST /api/zonas/{codigo}/riego/simular` (body: `dosis_l_m2`) — proyección de humedad resultante. Read-only, no compromete nada. |
| 7 | Alertas de patrón | `IrrigationPatternAlertsCard` | `GET /api/predios/{id}/riego/alertas-patron` — sobre/sub-riego sostenido a lo largo de semanas. |

### 7.3 Backend nuevo (servicios y ml)

- `backend/app/ml/phenology.py` — acumulación de GDD (base por cultivo), curva de
  crecimiento esperada, etapa actual, días al próximo hito. Modelo interpretable,
  sin GPU. Siempre intervalo + confianza.
- `backend/app/ml/yield_forecast.py` — rendimiento esperado por zona (NDVI
  acumulado + GDD); intervalo + confianza.
- `backend/app/services/fenologia_service.py`, `rendimiento_service.py`,
  `balance_hidrico_service.py` (ET del cultivo con Kc por etapa + ET₀ de
  Open-Meteo), `riego_analytics_service.py` (plan vs ejecutado, ahorro, cola,
  patrón, simulador).
- `backend/app/services/crop_profiles.py` — extender con datos por cultivo:
  `gdd_base_c`, `gdd_por_hito` (`{floracion, maduracion, cosecha}`), `kc_por_etapa`,
  `rendimiento_ref_qq_ha`, etapas fenológicas.
- `backend/app/models/` — `fenologia.py`, `rendimiento.py`, `balance_hidrico.py`,
  `riego_analytics.py` (todos Pydantic, vocabulario de dominio en español).
- `backend/app/api/inteligencia.py` / router nuevo `riego.py` — validan y delegan.
- Fecha de siembra por zona: campo `fecha_siembra` en el modelo `Zona` (o en la
  config del predio); `seed_demo` la deriva del inicio de la serie sintética.

### 7.4 Nota

D es la fase más grande y probablemente merezca su **propio sub-spec** antes de
su plan de implementación (los modelos de fenología, ET y rendimiento tienen
matices agronómicos que conviene cerrar con Jhail). Este documento fija el
alcance y los seams; el detalle fino se acuerda al llegar a D.

---

## 8. Fase E — Movimiento y pulido

- Activar `framer-motion` (instalado, sin usar): entrada escalonada de tarjetas,
  transición entre rutas, cambio de pestaña Predicciones/Riego, aparición de
  alertas, "draw" de los gráficos. Todo **congelado bajo
  `prefers-reduced-motion`** (regla de `PRODUCT.md`).
- Micro-interacciones: hover de tarjetas, foco visible, estados de carga con
  esqueleto en vez de spinner.
- Pase de `impeccable` (polish/audit/critique) y `frontend-design` sobre cada
  pantalla; jerarquía visual, tipografía (Fira Code para numérico), espaciado.
- `superpowers:dispatching-parallel-agents` para pantallas independientes
  (dashboard, historial, automatización, configuración) cuando no compartan
  estado ni orden.

## 9. Fase F — Cierre MVP

- `backend/.venv/Scripts/pytest` **completo** verde (hoy 106).
- E2E Playwright (`frontend/scripts/e2e.mjs`, `e2e-access.mjs`) actualizados.
- Screenshots nuevas en `docs/screenshots/`.
- Barrido manual: ninguna ruta queda vacía, rota o con placeholder; todo dato
  sintético etiquetado; el aviso "la decisión la toma el profesional a cargo"
  visible donde aparezca una recomendación.

---

## 10. Riesgos y notas

- **"Cada hora/minuto" en NDVI no es físicamente posible** con óptico gratuito
  (Sentinel-2 revisita ~5 días). El "tiempo real" honesto está en la capa de
  clima/balance hídrico (Open-Meteo, horario) y en la capa visual GIBS (~3 h).
  La UI declara la antigüedad de cada dato; no se promete lo que no se cumple.
- **Copernicus Data Space** exige registro y client credentials OAuth. Hasta
  tenerlas, `/mapa` y Predicción funcionan con datos sintéticos **etiquetados**;
  ninguna pantalla queda vacía.
- **pywebview en Windows** usa el runtime WebView2 de Edge. Si falta en alguna
  máquina, el arranque cae a navegador con mensaje accionable.
- **Git**: sin repo activo no hay commits ni push. Se puede `git init` local
  cuando Jhail lo autorice; el push a `origin/main` sigue necesitando su visto
  bueno explícito cada vez (`CLAUDE.MD`).
- **Alcance de D**: si al detallar D crece más de lo previsto, se corta en un
  sub-spec propio y su plan aparte, sin arrastrar a C ni a E.

## 11. Reglas del repo respetadas

Backend Python/FastAPI; lógica en `services/` + `ml/`, routers solo validan y
delegan; modelos Pydantic con vocabulario de dominio en español; toda fuente
externa detrás de `Protocol` (`RemoteDataProvider`, nuevo `ClimateDataProvider`);
la IA recomienda y nunca ejecuta; la capa predictiva siempre devuelve intervalo
+ confianza; sin secretos en el código (todo por `.env`); cada archivo abre con
comentario de cabecera (propósito/entradas/salidas); cada fase cierra con sus
tests en verde; por defecto se corren solo los tests tocados.
