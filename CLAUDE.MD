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
- Para ahorrar tiempo y tokens solo corre los tests que sean necesarios, relacionados a los archivos modificados. Solo cambia esto si en el prompt te especifico con detalle que corras todos los tests.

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
- **No se sube nada a GitHub sin autorización explícita de Jhail**, cada vez.
  `origin/main` (repo `baezjhail-design/Bloomwatch-RD`) ya tiene hasta
  `PHASE 8.1 COMPLETE` (`00699e2`). Commitear el backend está permitido desde la
  Fase 8.1; el push sigue necesitando su visto bueno explícito.
- **Cuentas y PII.** Las contraseñas se guardan solo como hash Argon2id
  (irreversible), nunca cifradas. El correo y el teléfono se guardan cifrados en
  reposo con AES-256-GCM (`ACCESS_ENCRYPTION_KEY`). El correo además lleva un
  hash HMAC-SHA256 para poder buscarlo sin descifrar.

## Estructura del monorepo

```
main.py         ENTREGABLE. `python main.py` levanta TODO en un proceso y un
                puerto. Se re-ejecuta solo bajo backend/.venv si lo lanzaste con
                otro intérprete; siembra la demo, arranca el simulador en un
                thread, levanta uvicorn y abre el navegador (OPEN_BROWSER).
backend/
  app/
    api/        routers FastAPI por dominio (validan y delegan)
      health.py         GET /api/health  (incluye persistence.{backend,online,degraded})
      providers.py      GET /api/providers
      telemetry.py      ingesta ESP32 + config + última lectura por zona
      scada.py          grid, KPIs, detalle de zona, alertas
      inteligencia.py   predicción, recomendación y aprobación
      mapa.py           GET /api/mapa/zonas-verdes  (parcelas vegetadas candidatas)
    access/     login / registro de agricultores (Fase 8.1) — subsistema propio
      crypto.py     Argon2id (password) · AES-256-GCM (PII) · HMAC (lookup) · token de enlace
      store.py      LocalAccountStore (JSON) · SupabaseAccountStore · ResilientAccountStore (failover)
      service.py    orquesta register / verify / resend / login / logout / me
      router.py     /api/access/*  +  errores tipados → códigos HTTP
      email.py      correo de verificación por SMTP real; errores → 503 accionable
      models.py     Cuenta (PII cifrada) · CuentaPublica · Empresa · requests
      tokens.py     códigos de 6 dígitos (TTL 15 min, cooldown 5 min) + sesiones bearer
    services/   lógica de negocio
      telemetry_service.py       payload de dispositivo → LecturaRemota (fuente="sensor")
      device_registry.py         cache en memoria: última señal/batería/zona por dispositivo
      health_service.py          motor de análisis → EstadoZona (score 0-100 + semáforo + factores)
      crop_profiles.py           rangos y pesos por cultivo, como datos (el score no hardcodea pesos)
      alert_service.py           EstadoZona → Alerta, con anti-spam de 30 min
      scada_service.py           arma ScadaGrid / ZonaDetalle / PredioKpis en una pasada
      recommendation_service.py  construye Recomendacion + traza de aprobación (garantía de producto)
      mapa_service.py            muestrea el viewport → zonas verdes con NDVI ≥ 0.42
    ml/         capa predictiva (modelos lineales; interpretables, sin GPU)
      forecast.py       humedad a 6/12/24 h y score a 3/7 d (Ridge)
      risk.py           P(crítico en 48 h) — pasa por get_model("risk"), fallback heurístico
      model_bundle.py   get_model("risk"|"recomendacion"|"alerta") → .joblib si existe, si no None
      features.py       FEATURE_SPEC + build_features(): fusiona telemetría ESP32 + satélite + eventos
      MODEL_CONTRACT.md forma del artefacto que espera el seam
      artifacts/        modelos serializados con joblib (risk_critico_48h.joblib)
      neural/README.md  plan de migración a LSTM — NO implementado, es solo la nota de decisión
    models/     modelos Pydantic de dominio (+ mapa.py, telemetry.py, scada.py, prediccion.py)
    providers/  interfaces (base.py) + factory + demo deterministas + stubs reales
    db/         cliente Supabase, schema.sql, repositorios (modo DEMO en memoria)
      connectivity.py   ¿se puede escribir en Supabase ahora? probe + rol del JWT (service_role)
    core/       config, settings y el reloj de análisis (clock.py, congelable en demo)
    main.py     app ASGI (API + build de React con catch-all SPA). La importa el main.py de la raíz.
  tests/        106 tests, verdes
  requirements.txt   + argon2-cffi, cryptography, email-validator
frontend/       React 19 + Vite + TS + Tailwind v4 + TanStack Query + react-router 7
  src/access/   pantalla de acceso (gate antes del dashboard) — ver Fase 8.1 / 8.2
  src/features/cropmap/   mapa de cultivos (Leaflet + Esri) — reemplaza "Vista satelital"
  dist/         build versionado, para que `python main.py` corra sin Node
  scripts/      e2e.mjs (flujo completo) · e2e-access.mjs (registro→verificación→dashboard)
simulator/      esp32_simulator.py — N dispositivos ESP32 simulados (stdlib); start_in_thread()
scripts/        seed_demo.py (dataset de demo) · train_models.py (clasificador de riesgo)
docs/           HARDWARE.md · INTEGRACION.md (contrato) · screenshots/
.env.example    todos los slots de config (placeholders). `.env` real nunca se sube.
```

## Punto de entrada

`main.py` en la **raíz del monorepo** es el entregable: `python main.py` levanta
todo el producto en un proceso y un puerto (build de React en `/` con catch-all
SPA, API en `/api`, siembra de demo, simulador en un thread, apertura del
navegador). Se **re-ejecuta solo bajo `backend/.venv`** si lo lanzaste con otro
Python (por `subprocess`, no `os.execv` — las rutas con espacios de Windows).
`Ctrl+C` apaga todo sin dejar procesos. Errores accionables, no stacktraces.

`backend/app/main.py` es la app ASGI que ese lanzador importa. Registra los
routers `health`, `providers`, `telemetry`, `scada`, `inteligencia`, `mapa` y
`access`. Para desarrollo del backend suelto: `uvicorn app.main:app --reload`
desde `backend/`.

## Cómo levantar el producto

```bash
cd backend && python -m venv .venv
.venv\Scripts\pip install -r requirements.txt      # Windows
cd .. && python main.py                             # abre http://localhost:8000
```

Health check: `GET http://localhost:8000/api/health` → `200`
(`status` puede ser `"ok"` o `"degraded"`; `degraded` es un estado válido —
p. ej. Supabase alcanzable pero con anon key).

## Cómo correr los tests

```bash
cd backend
.venv\Scripts\pytest                       # 106 tests
.venv\Scripts\pytest tests/test_access.py  # solo lo relacionado a un cambio
```

Regla de Jhail: **por defecto corré solo los tests relacionados a los archivos
que tocaste**, no la suite entera. Reservá un `pytest` completo para el cierre de
una fase, un commit que va a GitHub, o cuando lo pida explícitamente.

## Configuración

`.env` en la raíz del monorepo, copiado de `.env.example` (que tiene **todos** los
slots con placeholders). Ningún secreto vive en el código. Claves:

| Variable | Para qué |
|---|---|
| `SUPABASE_URL` / `SUPABASE_KEY` | proyecto Supabase + anon key (RLS) |
| `SUPABASE_SERVICE_KEY` | **service_role key** (secret). Sin ella el backend **no puede escribir** en Supabase (RLS 42501) y cae al store local |
| `DB_MODE` | `auto` (Supabase con conexión, local si no) · `local` · `supabase` |
| `ENV` | `development` \| `staging` \| `production` |
| `DEMO_MODE` | `true` (default): datos de muestra deterministas. Las **cuentas** usan siempre la persistencia real |
| `DEMO_FREEZE_CLOCK` | `true` (default): congela el "ahora" del análisis para que la demo se vea igual siempre |
| `RUN_SIMULATOR` | `true` (default): `python main.py` arranca el simulador ESP32 en un thread |
| `HOST` / `PORT` / `OPEN_BROWSER` | dónde bindea y si abre el navegador al estar listo |
| `ACCESS_ENCRYPTION_KEY` | base64 de 32 bytes — clave AES-256-GCM para la PII |
| `ACCESS_SESSION_SECRET` | secreto HMAC del lookup de correo y del token de enlace |
| `ACCESS_TOKEN_TTL_HOURS` / `ACCESS_CODE_TTL_MINUTES` / `ACCESS_RESEND_COOLDOWN_MINUTES` | 168 / 15 / 5 |
| `SMTP_HOST` … `SMTP_FROM`, `SMTP_STARTTLS` | envío real del correo de verificación (Gmail: app password) |
| `APP_PUBLIC_URL` | base para los enlaces dentro del correo |
| `DEVICE_KEYS` | claves aceptadas en el header `X-Device-Key`, separadas por coma |
| `NASA_POWER_ENABLED`, `SENTINEL_HUB_*`, `OPERATIONAL_API_*` | proveedores externos, se llenan cuando existan |

## Estado del código por fases

| Fase | Estado | Qué entregó |
|---|---|---|
| 0 — Esqueleto | ✅ | monorepo, FastAPI, `main.py`, health check, CORS |
| 1 — Modelo de dominio | ✅ | modelos Pydantic, `schema.sql`, repositorios DEMO en memoria |
| 2 — Providers | ✅ | interfaces + factory + demo deterministas + stubs `nasa_power`/`sentinel_hub`/`http_operational`, `/api/providers` |
| 3 — Telemetría ESP32 | ✅ | `models/telemetry.py`, `telemetry_service`, `device_registry`, `/api/telemetry` con `X-Device-Key`, `simulator/`, `docs/HARDWARE.md` |
| 4 — Análisis + SCADA | ✅ | `health_service`, `crop_profiles`, `alert_service` (anti-spam), `scada_service` (grid+detalle+KPIs en una pasada), router SCADA. Se cerró el gap provider↔repositorio: las lecturas de sensor del repo pisan por zona a las del provider |
| 5 — Predictivo + recomendación | ✅ | `ml/forecast.py` (Ridge, siempre intervalo+confianza), `ml/risk.py`, `recommendation_service` con traza de aprobación y contacto externo solo tras aprobación humana |
| 6/7 — Frontend completo | ✅ | Vite + React 19 + TS + Tailwind v4 + TanStack Query + react-router 7 + Chart.js + Leaflet. Dirección **"glass sobre blueprint"**. Nueve pantallas contra datos reales, sin placeholder. Endpoints de apoyo: `/api/predios/{id}/historial\|prediccion`, `/api/recomendaciones/{descartar,historial}`, `/api/automatizacion`, `/api/configuracion`, `/api/terrenos` |
| 8 — Entregable único + demo | ✅ | `python main.py` (un proceso/puerto), `scripts/seed_demo.py` (predio de tabaco del Cibao, 84 ha, 24 zonas A1..F4, 30 días sintéticos, 14 óptimo / 7 atención / 3 crítico, semilla fija), reloj congelable, simulador en thread, `Dockerfile` + `docker-compose.yml` (plan B), E2E Playwright, `docs/INTEGRACION.md` |
| 8.1 — Acceso + Supabase + seam ML | ✅ (`00699e2`, pusheada) | `backend/app/access/` + `frontend/src/access/` (login/registro, verificación por correo, Argon2id + AES-256-GCM); persistencia `DB_MODE=auto` con failover local; `schema.sql` con `empresa`/`agricultor` + RLS; seam ML (`ml/model_bundle.py`, `ml/features.py`); mapa de cultivos (`frontend/src/features/cropmap/`, Leaflet + Esri) reemplaza "Vista satelital"; `/api/mapa/zonas-verdes` |
| fix(8.1) | ⚠️ local, sin push (`aeb834d`) | `main.py` se re-ejecuta bajo `backend/.venv`; `access/email.py` convierte errores SMTP en 503 accionable; `db/connectivity.py` detecta la anon key (rol del JWT) y fuerza el store local; `test_health` acepta `degraded` |
| **8.2 — Rediseño de la pantalla de acceso** | 🚧 **sin commitear** | fondo de campo a pantalla completa (`AuthBackdrop.tsx`, SVG dibujado, blur 11 px + grano + lavado frío, deriva 120 s); instrumento glass que sigue el cursor en 3D + flotado; panel izquierdo en glass de acento translúcido con el **logo oficial reconstruido como SVG** (`BrandMark.tsx`); `Vignette.tsx` = 7 mini-escenas SVG animadas (una por frase, cross-fade, hover ralentiza); frases centradas + puntos de paginación; `access.css` (keyframes `bw-*`, fuera de `index.css`); `Button.tsx` con prop opcional `ripple` en los CTA. `tsc -b && vite build` y `oxlint` limpios; smoke en vivo con Playwright OK, 0 errores de consola |
| **A — Arranque de escritorio** | ✅ local (`main`, sin push) | `python main.py` abre una ventana de aplicación nativa (pywebview, con *fallback* a navegador si falta WebView2) en vez del navegador; recompila `frontend/dist` solo cuando `frontend/src`, `frontend/public/` o un archivo de config de build (`package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig*.json`, `index.html`, `.oxlintrc.json`) cambió desde el último build (huella en `frontend/dist/.build-stamp` por ruta + tamaño + hash de contenido, no mtime); si falta `npm` pero el `dist` existe, lo sirve igual (máquina limpia sin Node); `FORCE_REBUILD=true` lo fuerza. Nuevos `backend/app/core/frontend_build.py` y `backend/app/core/launcher.py` (uvicorn en un thread, ventana en el hilo principal); ajuste `APP_WINDOW` (default `true`). 126 tests verdes. |
| **B — Verdad de los datos** | ✅ local (`main`, sin push) | `MetaOrigen` (`models/origen.py`): cada valor medido de la API declara fuente + antigüedad. Nuevo `ClimateDataProvider` (`providers/base.py`) con `OpenMeteoProvider` en vivo (clima horario, sin API key) y `DemoClimateProvider` determinista. `CopernicusProvider` real de NDVI Sentinel-2 (OAuth client-credentials, Statistical API, máscara de nubes SCL) que queda **dormido** sin credenciales → `factory` sirve el provider demo y la UI marca el NDVI como sintético. `providers/gibs.py` = plantillas WMTS de NASA GIBS. `factory` elige real vs demo por env; `seed_demo` es no-op fuera de `DEMO_MODE`. Frontend: `OriginTag` (chip fuente por glifo+palabra+color), `DemoBanner` desestimable, `ConnectionPlug` del sidebar cableado a `/api/providers` (ya no miente "Conectado"). `docs/AUDITORIA_DATOS.md`: el código estaba limpio, sin basura de scaffolding. 146 tests verdes; `tsc`+`oxlint` limpios. |

### Estado de git

- `origin/main` = `00699e2 PHASE 8.1 COMPLETE`.
- Local por delante: `aeb834d fix(8.1): …` **sin pushear** (pendiente de que Jhail
  lo autorice — lo necesita para correr `python main.py` en su laptop).
- Working tree sin commitear: la **Fase 8.2** (nuevos `access/AuthBackdrop.tsx`,
  `access/BrandMark.tsx`, `access/Vignette.tsx`, `access/access.css`; modificados
  `AuthScreen`, `BlueprintPanel`, `LoginForm`, `RegisterForm`, `VerifyForm`,
  `components/ui/Button.tsx`; `frontend/dist` recompilado; screenshots
  `docs/screenshots/access-redesign-*.png`).

### Entorno local de Jhail (no en el repo)

- `.env` real ya configurado en su máquina: `SUPABASE_SERVICE_KEY` **es** una
  service_role key válida (las escrituras a Supabase funcionan), y el SMTP de
  Gmail (`smtp.gmail.com:587`, app password) **envía correos de verdad**. En otra
  máquina hay que recrear `.env` desde `.env.example`.
- Supabase `yzdryhovyzjrecxkirnq` — 9 tablas con RLS; `empresa` y `agricultor`
  ya tienen un **usuario de prueba bypass** (`baezjhail+bypass@gmail.com`, rol
  propietario, verificado, empresa "Finca Demo Tabacalera BloomWatch RD") que
  entra directo al dashboard. La contraseña la tiene Jhail; no va en el repo.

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
