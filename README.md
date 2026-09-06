# Bloom Watch RD 2.0

Módulo de **visibilidad remota de cultivos** para el sector agroindustrial. Se
integra como *add-on* a un sistema externo de riego automático.

## Qué hace y qué no hace

| Bloom Watch **sí** | Bloom Watch **no** |
|---|---|
| Observa el estado del cultivo con datos de campo y externos | Controla el riego |
| Analiza y detecta condiciones de riesgo | Ejecuta acciones sobre el terreno |
| **Recomienda** acciones al operador y al sistema de riego | Decide sin un humano que confirme |

Toda recomendación se marca como **sugerencia** y requiere la confirmación de un
profesional. Es un requisito de producto, no una limitación técnica.

## Estructura

```
backend/     API y motor de análisis (Python 3.11+ / FastAPI). Único ejecutable del producto.
frontend/    Dashboard React + Vite (Fase 6)
simulator/   Simulador de dispositivo de campo ESP32 (Fase 3)
docs/        Documentación técnica y de negocio, por fase
CLAUDE.md    Reglas del proyecto — leerlo antes de tocar código
```

`backend/app/main.py` es el **único punto de entrada** de todo el producto: sirve
la API y, cuando existe el build, también el dashboard.

## Puesta en marcha (backend)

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
# {"status":"ok","service":"bloom-watch-rd","version":"2.0.0","env":"development","demo_mode":true}
```

Documentación interactiva de la API: `http://localhost:8000/docs`.

## Tests

```bash
cd backend
.venv\Scripts\pytest
```

Cada fase se cierra únicamente con los tests en verde.

## Configuración

Copiar `.env.example` a `.env` (en la raíz de este directorio) y completar:

| Variable | Descripción |
|---|---|
| `SUPABASE_URL` | URL del proyecto Supabase |
| `SUPABASE_KEY` | API key del proyecto Supabase |
| `ENV` | `development` \| `staging` \| `production` |
| `DEMO_MODE` | `true` sirve datos de muestra deterministas para demos en vivo (default `true`) |

Ningún secreto vive en el código.

## Estado por fases

- [x] **Fase 0** — Esqueleto del monorepo, FastAPI, health check, tests.
- [x] **Fase 1** — Modelo de dominio: modelos Pydantic, `schema.sql`, repositorios con modo DEMO en memoria.
- [ ] **Fase 2** — Capa de providers: interfaces abstractas de las dos fuentes de datos + implementaciones demo + stubs de los proveedores reales.
- [ ] Fase 3 — Simulador de ESP32.
- [ ] Fase 4 — Motor de análisis y recomendación.
- [ ] Fase 5 — API de dominio completa.
- [ ] Fase 6 — Dashboard (React + Vite).
- [ ] Fase 7 — Integración con el sistema externo de riego.
- [ ] Fase 8 — Empaquetado: `main.py` sirve API + dashboard en un solo proceso.
