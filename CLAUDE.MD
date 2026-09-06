# Bloom Watch RD 2.0 — Reglas del proyecto

Este archivo lo leen desarrolladores **y** gente de negocio. Cada decisión
técnica del repo debe poder justificarse frente a un comprador o un socio
inversor, no solo frente a otro programador.

## Qué es Bloom Watch

Módulo de **visibilidad remota de cultivos** que se integra como *add-on* a un
sistema externo de riego automático. Bloom Watch **observa, analiza y
recomienda**. El sistema externo ejecuta el riego.

## Reglas duras (no negociables)

- Backend: Python 3.11+ / FastAPI. Sin lógica de negocio en otros lenguajes.
- Toda la lógica de negocio vive en `services/`. Las rutas en `api/` solo validan
  y delegan.
- Los modelos de dominio son Pydantic. Nada de dicts sueltos entre capas.
- Toda fuente de datos externa se accede por una interfaz abstracta
  (Protocol/ABC), nunca por llamadas directas desde un service.
- La IA **RECOMIENDA, no ejecuta**. Toda recomendación se marca como sugerencia y
  requiere confirmación de un profesional humano. Es un requisito de producto.
- Bloom Watch **NO controla el riego**. Emite señales y recomendaciones al
  sistema externo.
- Nada de secretos hardcodeados. Todo por variables de entorno.
- Cada fase debe dejar tests que pasen antes de darse por cerrada.

## Convenciones de código

- Todo el código, los identificadores y los nombres de archivo en inglés.
  - **Excepción — vocabulario de dominio.** Los modelos de dominio y sus campos
    van en español: `Predio`, `Zona`, `LecturaRemota`, `EventoOperativo`,
    `EstadoZona`, `Alerta`, `Recomendacion`, y campos como `humedad_suelo_pct`,
    `factores_riesgo` o `requiere_confirmacion_humana`, incluidos los literales
    (`"riego"`, `"fertilizacion"`, `"sistema_externo"`, `"optimo"`, …). El
    negocio agroindustrial dominicano piensa y habla en esos términos y este
    repo lo lee también gente de negocio. Todo lo demás —funciones, variables
    locales, clases de infraestructura, parámetros, comentarios, docstrings y
    nombres de archivo— en inglés. Parámetros de método que son parte del
    contrato de dominio (`desde`, `hasta`, `zona_ids`) pueden ir en español.
- Cada archivo abre con un comentario de cabecera que dice su propósito, sus
  entradas y sus salidas.
- Sin código muerto y sin cosas guardadas "por si acaso".
- Commits chicos y frecuentes con mensaje descriptivo: agentes editan este
  filesystem y el revert rápido importa.

## Estructura del monorepo

```
backend/
  app/
    api/        routers FastAPI por dominio (validan y delegan)
    services/   lógica de negocio
    models/     modelos Pydantic de dominio
    providers/  interfaces + implementaciones de fuentes de datos
    db/         cliente Supabase y repositorios
    core/       config, settings, dependencias
    main.py     ÚNICO punto de entrada del producto
  tests/
  requirements.txt
frontend/       React + Vite (Fase 6)
simulator/      simulador de ESP32 (Fase 3)
docs/           documentación por fase
```

## Punto de entrada

`backend/app/main.py` es el único punto de entrada de todo el producto.

- Como librería ASGI: `uvicorn app.main:app --reload` (desde `backend/`).
- Como script: `python app/main.py` (levanta uvicorn en `0.0.0.0:8000`).
- Sirve el build del frontend en `/` **solo si** existe `frontend/dist`
  (se completa en Fase 8).

## Cómo levantar el backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # Windows
uvicorn app.main:app --reload
```

Health check: `GET http://localhost:8000/api/health` → `200`.

## Cómo correr los tests

```bash
cd backend
.venv/Scripts/pytest
```

Verde obligatorio antes de cerrar cualquier fase.

## Configuración

Variables en `.env` (raíz del monorepo, copiado de `.env.example`):
`SUPABASE_URL`, `SUPABASE_KEY`, `ENV`, `DEMO_MODE` (bool, default `True`).

`DEMO_MODE=True` hace que el producto sirva datos de muestra deterministas para
que una demo en vivo nunca dependa de servicios externos ni de la conectividad
del campo.

## Contexto agroindustrial (tenerlo presente siempre)

Cultivos delicados, personal de campo no técnico, conectividad limitada. El
cliente final compra **tranquilidad operativa**, no features.
