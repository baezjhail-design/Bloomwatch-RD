# Bloom Watch RD 2.0

Módulo de **visibilidad remota de cultivos** para el sector agroindustrial. Se
integra como *add-on* a un sistema externo de riego automático.

## Qué hace y qué no hace

| Bloom Watch **sí** | Bloom Watch **no** |
|---|---|
| Observa el estado del cultivo con datos de campo y externos | Controla el riego |
| Analiza y detecta condiciones de riesgo | Ejecuta acciones sobre el terreno |
| Predice el riesgo a corto plazo (humedad, salud, 48 h crítico) | Decide sin un humano que confirme |
| **Recomienda** acciones al operador y al sistema de riego | Contacta al sistema externo sin aprobación de un profesional |

Toda recomendación se marca como **sugerencia** y requiere la confirmación de un
profesional. Es un requisito de producto, no una limitación técnica: el sistema
externo de riego solo se contacta desde el paso de aprobación, con el nombre del
profesional que aprobó en la traza.

## Arranque rápido (menos de 5 minutos)

Un solo comando levanta **todo el producto** —frontend compilado + API + datos de
demo + simulador de campo— en **un proceso y un puerto**:

```bash
cd backend && python -m venv .venv
.venv\Scripts\pip install -r requirements.txt        # Windows
# source .venv/bin/activate && pip install -r requirements.txt   # Linux/Mac
cd ..

python main.py
```

`main.py` se **re-ejecuta solo** con `backend/.venv` si lo lanzaste con otro
Python, así que `python main.py` funciona con cualquier intérprete del PATH. Si el
venv no existe todavía, el mensaje te dice cómo crearlo.

Salida esperada; al final **abre solo el navegador** en `http://localhost:8000`
(`OPEN_BROWSER=false` lo desactiva para máquinas headless o Docker):

```
Bloom Watch RD  -  arranque unico
  ok  frontend    build presente (frontend\dist)
  ..  datos       cargando dataset de demo
  Estado       14 optimo / 7 atencion / 3 critico
  ok  simulador   6 dispositivos ESP32 en un thread (RUN_SIMULATOR)
  ->  Abri en el navegador:  http://localhost:8000
```

`python main.py`, en orden y sin intervención manual:

1. usa `frontend/dist` si existe; si no, lo compila con `npm` (necesita Node 20+);
2. monta el build de React en `/` con *catch-all* a `index.html` (el routing de
   React sobrevive a un refresh de una ruta interna, sin 404);
3. sirve la API completa bajo `/api`;
4. siembra los datos de demo (`scripts/seed_demo.py`) si `DEMO_MODE=true`;
5. arranca el simulador de ESP32 en un thread, si `RUN_SIMULATOR=true`;
6. levanta uvicorn e imprime la URL.

`Ctrl+C` detiene todo sin dejar procesos colgados. Si algo falla (build ausente,
puerto ocupado, Supabase caída) el mensaje en consola es claro y accionable, no un
stacktrace.

### Modo demo a prueba de fallos

Con `DEMO_MODE=true` (por defecto) el sistema funciona completo **sin Supabase,
sin internet y sin hardware**. Si la conexión se cae en medio de una
presentación, la demo no se cae: todos los datos son deterministas y locales, y el
reloj de análisis está congelado (`DEMO_FREEZE_CLOCK=true`) para que la demo se
vea **igual cada vez que se corre**.

### Cuentas y persistencia (Fase 8.1)

El acceso de agricultores usa una **capa de persistencia con failover**
(`DB_MODE=auto`): escribe en Supabase cuando hay conexión y clave, y cae solo a
un store local en archivo cuando no — el "sistema de emergencia offline".
`GET /api/health` reporta `persistence.backend` (`supabase` | `local`) y marca
`degraded` cuando debería estar online y no puede.

- **Contraseñas**: hash Argon2id (irreversible). **Teléfono y correo**: cifrados
  en reposo con AES-256-GCM (`ACCESS_ENCRYPTION_KEY`).
- **Verificación por correo**: código de 6 dígitos + enlace, por SMTP real
  (`SMTP_*` en `.env`). El enlace abre `/email_confirmation.html`. Reenvío con
  cooldown de 5 minutos.
- Para que el backend **escriba** en Supabase hace falta la **service_role key**
  en `SUPABASE_SERVICE_KEY` (Supabase → Project Settings → API → `service_role`,
  la marcada como *secret*). La `anon` key no sirve: RLS bloquea toda escritura y
  `GET /api/health` lo reporta como `persistence.degraded`. Sin la service_role
  key el acceso corre contra el store local.
- El correo de verificación sale por **SMTP real**. Con `SMTP_HOST` vacío o sin
  credenciales, `register` devuelve un **503 con mensaje accionable** (no un 500):
  falta `SMTP_USER` / `SMTP_PASSWORD`, credenciales rechazadas, etc. Para Gmail:
  `smtp.gmail.com`, puerto `587`, usuario tu dirección, contraseña una *app
  password*, `SMTP_FROM="Bloom Watch RD <tu-dirección>"`.

La pantalla de acceso aparece **antes** que el dashboard.

### Rediseño de la pantalla de acceso (Fase 8.2, en curso)

La pantalla de acceso tiene su propio sistema visual, aparte del dashboard
(`frontend/src/access/`): un **fondo de campo** a pantalla completa dibujado en
SVG (`AuthBackdrop.tsx`, con blur suave + grano + lavado frío y una deriva lenta),
un instrumento *glass* que sigue el cursor en 3D, el **logo oficial** reconstruido
como SVG monocromo (`BrandMark.tsx`), y una **viñeta de 7 mini-escenas SVG**
animadas (`Vignette.tsx`), una por cada frase, con su frase centrada debajo y
puntos de paginación. Toda la animación vive en `access.css` (keyframes `bw-*`,
fuera de `index.css`) y se **congela con `prefers-reduced-motion`**. El fondo
dibujado se puede reemplazar por una foto real dejándola en `src/access/assets/`.

### Docker (plan B)

`python main.py` es el plan A. Como respaldo, en una máquina limpia:

```bash
docker compose up --build
# luego abrir http://localhost:8000
```

`docker-compose.yml` envuelve exactamente la misma app de un solo proceso.

## Estructura del monorepo

```
backend/
  app/
    api/        routers FastAPI por dominio (validan y delegan)
      health.py         GET  /api/health
      providers.py      GET  /api/providers
      telemetry.py      POST /api/telemetry  ·  config y última lectura por zona
      scada.py          grid, KPIs, detalle de zona, alertas
      inteligencia.py   predicción, recomendación y aprobación
    services/   lógica de negocio (todo el dominio vive aquí)
      telemetry_service.py    ingesta de telemetría → LecturaRemota
      device_registry.py      última señal/batería por dispositivo (cache en memoria)
      health_service.py       motor de análisis: score 0-100 + semáforo + factores
      crop_profiles.py        rangos y pesos por cultivo, como datos
      alert_service.py        alertas con anti-spam de 30 min, mensajes concretos
      scada_service.py        arma grid + detalle + KPIs en una sola pasada
      recommendation_service.py  construye Recomendacion y guarda la traza de aprobación
    ml/         capa predictiva (modelos lineales; nunca ejecuta nada)
      forecast.py    humedad a 6/12/24 h y score a 3/7 d (Ridge)
      risk.py        probabilidad de "crítico" en 48 h (LogisticRegression + fallback heurístico)
      artifacts/     modelos serializados (risk_critico_48h.joblib)
      neural/README.md   plan de migración a LSTM — NO implementado
    models/     modelos Pydantic de dominio (vocabulario en español)
    providers/  interfaces abstractas + implementaciones demo + stubs reales
    access/     login / registro de agricultores (Fase 8.1): crypto, store con failover, service, router, email
    db/         cliente Supabase, schema.sql, repositorios (modo DEMO), connectivity.py (¿se puede escribir?)
    core/       config, settings y el reloj de análisis (clock.py, congelable)
    main.py     app FastAPI (API + build de React con catch-all SPA)
  tests/        106 tests, verdes
  requirements.txt   + argon2-cffi, cryptography, email-validator
main.py         ENTREGABLE: `python main.py` levanta todo en un proceso/puerto;
                se re-ejecuta solo bajo backend/.venv y abre el navegador
Dockerfile      imagen única (plan B); docker-compose.yml la envuelve
frontend/       Dashboard React 19 + Vite + Tailwind v4 (9 pantallas); dist/ versionado
  src/access/          pantalla de acceso (gate antes del dashboard)
  src/features/cropmap/ mapa de cultivos (Leaflet + Esri) — reemplaza "Vista satelital"
  scripts/      e2e.mjs (flujo end-to-end) · e2e-access.mjs (registro → verificación → dashboard)
simulator/      esp32_simulator.py — N dispositivos ESP32 (stdlib); start_in_thread()
scripts/        seed_demo.py (dataset de demo) · train_models.py (clasificador de riesgo)
docs/           HARDWARE.md · INTEGRACION.md (contrato) · screenshots/
CLAUDE.MD       reglas del proyecto — leerlo antes de tocar código
```

El **entregable** es `main.py` en la raíz: `python main.py` (ver *Arranque rápido*
arriba). `backend/app/main.py` es la app ASGI que ese lanzador importa; también se
puede correr suelta con `uvicorn app.main:app --reload` para desarrollo del backend.

## Desarrollo del backend

Requisitos: Python 3.11 o superior.

```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt      # Windows
# source .venv/bin/activate && pip install -r requirements.txt   # Linux/Mac

uvicorn app.main:app --reload
```

Verificación rápida:

```bash
curl http://localhost:8000/api/health
# {"status":"ok","service":"bloom-watch-rd","version":"2.1.0","env":"development",
#  "demo_mode":true,"persistence":{"backend":"supabase","online":true,"degraded":false}}
# status "degraded" es válido: p. ej. Supabase alcanzable pero con anon key.
```

Documentación interactiva de la API: `http://localhost:8000/docs`.

## Simulador de campo (ESP32)

Alimenta la ingesta de telemetría con dispositivos simulados: drift realista,
pérdida ocasional de señal y batería que se descarga. Solo librería estándar.

```bash
python simulator/esp32_simulator.py --devices 6 --interval 5
# POSTea a http://127.0.0.1:8000/api/telemetry con la clave demo-device-key-001
```

## Superficie de la API

| Grupo | Endpoints |
|---|---|
| Salud | `GET /api/health` (incluye `persistence`) |
| Providers | `GET /api/providers` |
| Telemetría | `POST /api/telemetry` · `GET /api/telemetry/config/{device_id}` · `GET /api/telemetry/{zona_codigo}/latest` |
| SCADA | `GET /api/predios/{id}/scada` · `GET /api/predios/{id}/kpis` · `GET /api/zonas/{codigo}/detalle` · `GET /api/alertas` · `POST /api/alertas/{id}/reconocer` |
| Inteligencia | `GET /api/zonas/{codigo}/prediccion` · `GET /api/zonas/{codigo}/recomendacion` · `GET /api/predios/{id}/recomendaciones` · `POST /api/recomendaciones/{id}/aprobar` |
| Apoyo dashboard | `GET /api/predios/{id}/historial` · `GET /api/predios/{id}/prediccion` · `/api/recomendaciones/{descartar,historial}` · `/api/automatizacion` · `/api/configuracion` · `/api/terrenos` |
| Mapa de cultivos | `GET /api/mapa/zonas-verdes?bbox=&limit=` |
| Acceso (Fase 8.1) | `POST /api/access/{register,verify,verify-link,resend,login,logout}` · `GET /api/access/{me,empresas}` |

## Tests

```bash
cd backend
.venv\Scripts\pytest
```

Cada fase se cierra con la suite completa en verde: **106 tests** (`test_models`,
`test_health`, `test_providers`, `test_repositories`, `test_analysis`,
`test_telemetry`, `test_inteligencia`, `test_access`, `test_ml_seam`,
`test_cropmap`). Para el trabajo del día a día se corren **solo los tests
relacionados** al cambio, no la suite entera.

## Configuración

Copiar `.env.example` a `.env` (en la raíz de este directorio) y completar. El
`.env.example` lleva **todos** los slots con placeholders; ningún secreto vive en
el código.

| Variable | Descripción |
|---|---|
| `SUPABASE_URL` / `SUPABASE_KEY` | proyecto Supabase + anon key |
| `SUPABASE_SERVICE_KEY` | service_role key (secret) — necesaria para que el backend **escriba** en Supabase |
| `DB_MODE` | `auto` (default) \| `local` \| `supabase` — enrutado de la persistencia con failover |
| `ENV` | `development` \| `staging` \| `production` |
| `DEMO_MODE` | `true` (default): datos de muestra deterministas. Las cuentas usan siempre la persistencia real |
| `DEMO_FREEZE_CLOCK` | `true` (default): congela el "ahora" del análisis |
| `RUN_SIMULATOR` | `true` (default): `python main.py` arranca el simulador ESP32 en un thread |
| `HOST` / `PORT` / `OPEN_BROWSER` | bind del proceso y apertura del navegador |
| `ACCESS_ENCRYPTION_KEY` / `ACCESS_SESSION_SECRET` | AES-256-GCM de la PII y HMAC del lookup / token de enlace |
| `ACCESS_TOKEN_TTL_HOURS` / `ACCESS_CODE_TTL_MINUTES` / `ACCESS_RESEND_COOLDOWN_MINUTES` | 168 / 15 / 5 |
| `SMTP_HOST` … `SMTP_FROM`, `SMTP_STARTTLS`, `APP_PUBLIC_URL` | correo de verificación real |
| `DEVICE_KEYS` | claves aceptadas en el header `X-Device-Key`, separadas por coma |
| `NASA_POWER_ENABLED`, `SENTINEL_HUB_*`, `OPERATIONAL_API_*` | proveedores externos, se llenan cuando existan |

## Estado por fases

### Completadas

- [x] **Fase 0 — Esqueleto.** Monorepo, FastAPI, `main.py` único, health check, CORS, tests base.
- [x] **Fase 1 — Modelo de dominio.** Modelos Pydantic (`Predio`, `Zona`, `LecturaRemota`, `EventoOperativo`, `EstadoZona`, `Alerta`, `Recomendacion`), `schema.sql`, repositorios con modo DEMO en memoria.
- [x] **Fase 2 — Capa de providers.** Interfaces abstractas (`RemoteDataProvider`, `OperationalDataProvider`), factory, implementaciones demo deterministas y stubs de proveedores reales (`nasa_power`, `sentinel_hub`, `http_operational`). Endpoint `/api/providers`.
- [x] **Fase 3 — Ingesta de telemetría ESP32.** Contrato de cable (`models/telemetry.py`), `telemetry_service`, `device_registry`, router `/api/telemetry` con auth por `X-Device-Key`, y `simulator/esp32_simulator.py`. Doc `docs/HARDWARE.md`.
- [x] **Fase 4 — Motor de análisis + SCADA.** `health_service` (score compuesto + semáforo + factores en español), `crop_profiles`, `alert_service` (anti-spam), `scada_service` (grid + detalle + KPIs en una pasada), router SCADA.
- [x] **Fase 5 — Capa predictiva + recomendación.** `ml/forecast.py` (Ridge, siempre intervalo + confianza), `ml/risk.py` (LogisticRegression + fallback heurístico), `scripts/train_models.py`, `recommendation_service` con traza de aprobación y garantía de contacto externo solo tras aprobación humana. Router `/api/.../prediccion|recomendacion|aprobar`.
- [x] **Fase 6/7 — Frontend completo.** `frontend/` con Vite + React 19 + TypeScript + Tailwind v4 + TanStack Query + react-router 7. Dirección visual **"glass sobre blueprint"** (base "Híbrido técnico" + superficies de vidrio esmerilado sobre la grilla blueprint). Pantallas contra datos reales del backend, sin datos placeholder: Dashboard, Mapa SCADA, Vista Satelital (luego reemplazada por **Mapa de cultivos** en 8.1), Historial y Tendencias (Chart.js + export CSV), Recomendaciones IA (aprobar con diálogo → sistema externo, descartar, historial), Predicción & Riego (forecast con banda de confianza, ranking 48 h, calendario de riego), Automatización (reglas on/off + umbrales editables por cultivo), Configuración (predio/zonas, flota ESP32, selección de provider). Menú móvil. Endpoints de apoyo nuevos: `/api/predios/{id}/historial`, `/api/predios/{id}/prediccion`, `/api/recomendaciones/{descartar,historial}`, `/api/automatizacion`, `/api/configuracion`, `/api/terrenos`. Se cerró el gap provider↔repositorio (la telemetría del simulador ahora mueve el grid SCADA). **94 tests, todos en verde.**

- [x] **Fase 8 — Entregable único + demo de alto riesgo.** `python main.py` en la
  raíz levanta todo el producto en un proceso y un puerto: build de React servido
  en `/` con *catch-all* SPA, API en `/api`, `scripts/seed_demo.py` (predio de
  tabaco del Cibao, 84 ha, 24 zonas A1..F4, 30 días de historia sintética,
  distribución 14 óptimo / 7 atención / 3 crítico, semilla fija), reloj de
  análisis congelado (`DEMO_FREEZE_CLOCK`), simulador de ESP32 en un thread
  (`RUN_SIMULATOR`), apagado limpio con `Ctrl+C` y errores accionables. Modo demo
  a prueba de fallos (sin Supabase / sin internet / sin hardware). `Dockerfile` +
  `docker-compose.yml` como plan B. E2E con Playwright (`frontend/scripts/e2e.mjs`,
  screenshots en `docs/screenshots/`) del flujo dashboard → grilla → detalle de
  zona → recomendación → aprobación → acuse del sistema externo. `docs/INTEGRACION.md`
  con diagramas Mermaid del contrato de integración. Carga del dashboard < 0,6 s
  con datos de demo. **94 tests, todos en verde.**

- [x] **Fase 8.1 — Acceso, Supabase y modelo ML.**
  - **Login / registro de agricultores** (`backend/app/access/`, `frontend/src/access/`):
    pantalla split-screen antes del dashboard, verificación por correo (código +
    enlace, SMTP real, `email_confirmation.html`, reenvío con cooldown de 5 min),
    Argon2id para contraseñas y AES-256-GCM para PII. Campos: nombre, teléfono,
    correo, rol, empresa (con alta de empresa nueva), contraseña + confirmación.
  - **Supabase + failover offline**: capa de persistencia `DB_MODE=auto` que usa
    Supabase con conexión y cae sola al store local sin ella; `schema.sql`
    aplicado (dominio + `empresa` / `agricultor`, RLS activada). `GET /api/health`
    reporta `persistence`.
  - **Seam del modelo ML** (`ml/model_bundle.py`, `ml/features.py`,
    `ml/MODEL_CONTRACT.md`): un `.joblib` por tipo (`risk` / `recomendacion` /
    `alerta`) se enchufa sin tocar código; hasta entonces corre la heurística.
    `build_features` fusiona telemetría ESP32 + datos satelitales/digitales.
  - **Mapa de cultivos** (reemplaza "Vista satelital"): Leaflet con capa satelital
    real (Esri World Imagery) + OSM, zonas verdes candidatas seleccionables →
    panel lateral con NDVI / humedad / calidad de tierra → alta al SCADA. Cae a
    lista si no hay tiles. Endpoint `GET /api/mapa/zonas-verdes`.
  - **106 tests en verde** + E2E de acceso (`frontend/scripts/e2e-access.mjs`).
  - Commiteada y **pusheada** a `origin/main` como `PHASE 8.1 COMPLETE`.
  - Fix posterior (`aeb834d`, local, **sin pushear**): `main.py` se re-ejecuta
    bajo `backend/.venv`; los errores de SMTP salen como 503 accionable; la
    detección de anon key fuerza el store local.

### En curso

- [ ] **Fase 8.2 — Rediseño de la pantalla de acceso.** Sistema visual propio
  para `frontend/src/access/`, separado del dashboard: fondo de campo a pantalla
  completa (`AuthBackdrop.tsx`, SVG dibujado, blur 11 px + grano + lavado frío,
  deriva 120 s ≈ 0,2×), instrumento *glass* que sigue el cursor en 3D + flotado,
  **logo oficial** reconstruido como SVG monocromo (`BrandMark.tsx`),
  `Vignette.tsx` con **7 mini-escenas SVG animadas** (una por frase, cross-fade,
  hover ralentiza) + frase centrada + puntos de paginación, `access.css`
  (keyframes `bw-*`, fuera de `index.css`, todo se congela con
  `prefers-reduced-motion`), y `Button.tsx` con prop opcional `ripple` en los
  CTA. `tsc -b && vite build` y `oxlint` limpios; smoke en vivo con Playwright
  (login con el usuario bypass → dashboard) sin errores de consola. Screenshots
  en `docs/screenshots/access-redesign-*.png`. **Sin commitear.**

## Estado del repositorio

Rama `main`. Repo remoto: `github.com/baezjhail-design/Bloomwatch-RD`.

- `origin/main` = `00699e2 PHASE 8.1 COMPLETE` (subido en commits por fase:
  `PHASE 3-7`, `PHASE 8`, `PHASE 8.1 COMPLETE`).
- Local por delante: `aeb834d fix(8.1): …` — **sin pushear**, pendiente de
  autorización de Jhail.
- *Working tree* sin commitear: la **Fase 8.2** (rediseño del acceso). Archivos
  nuevos `access/AuthBackdrop.tsx`, `access/BrandMark.tsx`, `access/Vignette.tsx`,
  `access/access.css`; modificados `AuthScreen`, `BlueprintPanel`,
  `LoginForm`/`RegisterForm`/`VerifyForm`, `components/ui/Button.tsx`;
  `frontend/dist` recompilado; screenshots `docs/screenshots/access-redesign-*`.

`frontend/dist` se versiona para que `python main.py` corra sin Node. `.env` nunca
se sube (`.env.example` tiene todos los slots). **No se sube nada a GitHub sin
autorización explícita de Jhail, cada vez.**

`.env` en la máquina de Jhail ya está configurado y funcionando (service_role key
de Supabase + SMTP de Gmail con app password); en otra máquina hay que recrearlo
desde `.env.example`. Existe un usuario de prueba *bypass* ya registrado y
verificado en Supabase (`baezjhail+bypass@gmail.com`) que entra directo al
dashboard; la contraseña la tiene Jhail (se compartió por chat, no va en el repo).
