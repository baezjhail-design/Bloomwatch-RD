# Bloom Watch RD 2.0 — Reglas del proyecto

Este archivo lo leen desarrolladores **y** gente de negocio. Cada decisión
técnica del repo debe poder justificarse frente a un comprador o un socio
inversor, no solo frente a otro programador.

## Qué es Bloom Watch

Módulo de **visibilidad remota de cultivos** que se integra como *add-on* a un
sistema externo de riego automático. Bloom Watch **observa, analiza,
predice y recomienda**. El sistema externo ejecuta el riego.

## Reglas duras (no negociables)

- Backend: Python 3.11+ / FastAPI. Sin lógica de negocio en otros lenguajes.
- Toda la lógica de negocio vive en `services/` (y la capa predictiva en `ml/`).
  Las rutas en `api/` solo validan y delegan.
- Los modelos de dominio son Pydantic. Nada de dicts sueltos entre capas.
- Toda fuente de datos externa se accede por una interfaz abstracta
  (Protocol/ABC), nunca por llamadas directas desde un service.
- La IA **RECOMIENDA, no ejecuta**. Toda recomendación se marca como sugerencia y
  requiere confirmación de un profesional humano. Es un requisito de producto.
- Bloom Watch **NO controla el riego**. El sistema externo solo se contacta
  desde `recommendation_service.approve()`, y solo después de que un profesional
  nombrado aprueba. `build_recommendation` nunca lo contacta.
- La capa predictiva nunca devuelve un número pelado: siempre intervalo +
  confianza. Y nunca ejecuta nada.
- Nada de secretos hardcodeados. Todo por variables de entorno.
- Cada fase debe dejar tests que pasen antes de darse por cerrada.

## Convenciones de código

- Todo el código, los identificadores y los nombres de archivo en inglés.
  - **Excepción — vocabulario de dominio.** Los modelos de dominio y sus campos
    van en español: `Predio`, `Zona`, `LecturaRemota`, `EventoOperativo`,
    `EstadoZona`, `Alerta`, `Recomendacion`, `PrediccionZona`, y campos como
    `humedad_suelo_pct`, `factores_riesgo` o `requiere_confirmacion_humana`,
    incluidos los literales (`"riego"`, `"fertilizacion"`, `"sistema_externo"`,
    `"optimo"`, …). El negocio agroindustrial dominicano piensa y habla en esos
    términos y este repo lo lee también gente de negocio. Todo lo demás
    —funciones, variables locales, clases de infraestructura, parámetros,
    comentarios, docstrings y nombres de archivo— en inglés. Parámetros de
    método que son parte del contrato de dominio (`desde`, `hasta`, `zona_ids`)
    pueden ir en español.
- Cada archivo abre con un comentario de cabecera que dice su propósito, sus
  entradas y sus salidas.
- Sin código muerto y sin cosas guardadas "por si acaso".
- Commits chicos y frecuentes con mensaje descriptivo: agentes editan este
  filesystem y el revert rápido importa.
- **No se sube nada a GitHub sin autorización explícita de Jhail.** `origin/main`
  tiene un proyecto viejo no relacionado; el trabajo real está solo en local.

## Estructura del monorepo

```
backend/
  app/
    api/        routers FastAPI por dominio (validan y delegan)
      health.py         GET /api/health
      providers.py      GET /api/providers
      telemetry.py      ingesta ESP32 + config + última lectura por zona
      scada.py          grid, KPIs, detalle de zona, alertas
      inteligencia.py   predicción, recomendación y aprobación
    services/   lógica de negocio
      telemetry_service.py       payload de dispositivo → LecturaRemota (fuente="sensor")
      device_registry.py         cache en memoria: última señal/batería/zona por dispositivo
      health_service.py          motor de análisis → EstadoZona (score 0-100 + semáforo + factores)
      crop_profiles.py           rangos y pesos por cultivo, como datos (el score no hardcodea pesos)
      alert_service.py           EstadoZona → Alerta, con anti-spam de 30 min
      scada_service.py           arma ScadaGrid / ZonaDetalle / PredioKpis en una pasada
      recommendation_service.py  construye Recomendacion + traza de aprobación (garantía de producto)
    ml/         capa predictiva (modelos lineales; interpretables, sin GPU)
      forecast.py    humedad a 6/12/24 h y score a 3/7 d (Ridge)
      risk.py        P(crítico en 48 h) — LogisticRegression con fallback heurístico
      artifacts/     modelos serializados con joblib (risk_critico_48h.joblib)
      neural/README.md   plan de migración a LSTM — NO implementado, es solo la nota de decisión
    models/     modelos Pydantic de dominio
    providers/  interfaces (base.py) + factory + demo deterministas + stubs reales
    db/         cliente Supabase, schema.sql, repositorios (modo DEMO en memoria)
    core/       config y settings
    main.py     ÚNICO punto de entrada del producto
  tests/        70 tests, verdes
  requirements.txt
frontend/       React + Vite (Fase 6, en diseño)
simulator/      esp32_simulator.py — N dispositivos ESP32 simulados (stdlib)
scripts/        train_models.py — entrena el clasificador de riesgo
docs/           HARDWARE.md + documentación por fase
```

## Punto de entrada

`backend/app/main.py` es el único punto de entrada de todo el producto. Registra
los routers `health`, `providers`, `telemetry`, `scada`, `inteligencia`.

- Como librería ASGI: `uvicorn app.main:app --reload` (desde `backend/`).
- Como script: `python app/main.py` (levanta uvicorn en `0.0.0.0:8000`).
- Sirve el build del frontend en `/` **solo si** existe `frontend/dist`
  (se completa en Fase 9).

## Cómo levantar el backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # Windows
uvicorn app.main:app --reload
```

Health check: `GET http://localhost:8000/api/health` → `200`.
Simulador de campo: `python simulator/esp32_simulator.py --devices 6 --interval 5`.

## Cómo correr los tests

```bash
cd backend
.venv/Scripts/pytest
```

Verde obligatorio antes de cerrar cualquier fase. Estado actual: **70 pasando**.

## Configuración

Variables en `.env` (raíz del monorepo, copiado de `.env.example`):
`SUPABASE_URL`, `SUPABASE_KEY`, `ENV`, `DEMO_MODE` (bool, default `True`),
`DEVICE_KEYS` (claves del header `X-Device-Key`, separadas por coma).

`DEMO_MODE=True` hace que el producto sirva datos de muestra deterministas para
que una demo en vivo nunca dependa de servicios externos ni de la conectividad
del campo.

## Estado del código por fases

| Fase | Estado | Qué entregó |
|---|---|---|
| 0 — Esqueleto | ✅ commiteada | monorepo, FastAPI, `main.py` único, health check, CORS |
| 1 — Modelo de dominio | ✅ commiteada | modelos Pydantic, `schema.sql`, repositorios DEMO en memoria |
| 2 — Providers | ✅ commiteada | `base.py`, `factory`, demo deterministas, stubs `nasa_power`/`sentinel_hub`/`http_operational`, `/api/providers` |
| 3 — Telemetría ESP32 | ⚠️ sin commitear | `models/telemetry.py`, `telemetry_service`, `device_registry`, `/api/telemetry` con `X-Device-Key`, `simulator/esp32_simulator.py`, `docs/HARDWARE.md` |
| 4 — Análisis + SCADA | ⚠️ sin commitear | `health_service`, `crop_profiles`, `alert_service`, `scada_service`, `models/scada.py`, `/api/predios/{id}/scada\|kpis`, `/api/zonas/{codigo}/detalle`, `/api/alertas` |
| 5 — Predictivo + recomendación | ⚠️ sin commitear | `ml/forecast.py`, `ml/risk.py`, `scripts/train_models.py`, `recommendation_service`, `models/prediccion.py`, `/api/zonas/{codigo}/prediccion\|recomendacion`, `/api/predios/{id}/recomendaciones`, `POST /api/recomendaciones/{id}/aprobar` |

`git` local: `HEAD` en `PHASE 1 AND 2 COMPLETED`, por delante de `origin/main`.
Las Fases 3–5 están completas y con tests verdes pero **todavía sin commitear**;
no commitear ni hacer push sin que Jhail lo pida explícitamente.

### Fases pendientes

- **Fase 6 — Frontend base + Dashboard general + Mapa SCADA.** Vite + React +
  TypeScript + Tailwind + shadcn/ui, TanStack Query (refetch 30 s), Zustand,
  Framer Motion, Chart.js. Dirección visual **"Híbrido técnico"**: fondo claro y
  frío, grid tenue tipo blueprint, datos tabulares en monoespaciada (Fira Code),
  chips de estado sólidos verde/ámbar/rojo, lenguaje de dibujo de ingeniería.
  El **Dashboard general** es la portada (`/`); el **Mapa SCADA** pasa a `/scada`
  y deja de ser la pantalla de entrada, sin perder funcionalidad. Los otros 6
  ítems de navegación quedan como ruta + pantalla "En construcción". El bloque
  "RECOMENDACIÓN IA" del drawer es solo display + leyenda "La decisión final la
  toma el profesional a cargo" + botón "Ver en panel de riego →". Alcance
  adicional de esta fase: ~5 endpoints de lectura de apoyo para el dashboard
  (histórico de salud del predio, serie de humedad, eventos de riego agregados
  por día, lista de dispositivos, ranking de riesgo 48 h por zona) con tests.
- **Fase 7 — Vista Satelital avanzada.** Registro de terrenos por GeoJSON
  (leaflet-draw, turf.js para hectáreas), panel ambiental por terreno, alta a
  SCADA en un clic. Brainstorm y spec propios, aparte de la Fase 6.
- **Fase 8 — Integración con el sistema externo de riego.**
- **Fase 9 — Empaquetado.** `main.py` sirve API + `frontend/dist` en un proceso.

## Gap conocido a resolver en la Fase 6

`scada_service` lee las lecturas desde el **provider** (`remote.get_readings(...)`,
datos sintéticos), mientras que `telemetry_service.ingest` escribe en el
**repositorio en memoria** (`get_lectura_remota_repository()`). Son dos almacenes
distintos: hoy la telemetría del simulador **no llega al grid SCADA**. El arreglo
—fusionar, por zona, las lecturas de sensor del repositorio por encima de las del
provider— está planificado dentro de la Fase 6 y tiene que quedar con tests.

## Método de trabajo con Jhail

- **Modo bypass.** Decisiones de estructura, arquitectura o diseño (cómo se
  organiza una feature, qué expone una UI, cómo se parten los componentes): se
  pregunta antes. Tareas de desarrollo ya acordadas (escribir el código, corregir
  bugs, cablear una implementación): autonomía total, no preguntar.
- **Bugs de a uno.** Cuando reporta varios problemas, se reparan uno por uno y
  se prueba cada feature como si fuera un usuario antes de pasar al siguiente.
  Para lo visual o audible que no se puede verificar solo, decirlo y relanzar
  para que pruebe él mismo.
- Respuestas en español.

## Contexto agroindustrial (tenerlo presente siempre)

Cultivos delicados, personal de campo no técnico, conectividad limitada. El
cliente final compra **tranquilidad operativa**, no features.
