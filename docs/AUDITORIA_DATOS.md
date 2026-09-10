# Auditoría de datos — qué es real, qué es demo, qué se quitó

**Fecha:** 2026-09-09 · **Fase:** B (Verdad de los datos) · **Sub-tarea A del plan 7.1**

Objetivo: poder afirmar con certeza, mirando cualquier número o texto de la UI,
de dónde sale. Se recorrió todo `frontend/src` y `backend/app` buscando valores
hardcodeados fuera de la capa de providers, texto placeholder, props de prueba
olvidadas y endpoints que devuelven datos fijos sin pasar por un service.

## Resultado general

El código está limpio. **No se encontró basura de scaffolding**: ni "lorem
ipsum", ni `test123`, ni nombres de ejemplo genéricos, ni componentes con props
de prueba olvidadas, ni rutas de API que devuelvan datos inventados a mano.

Todo valor sintético que ve el usuario proviene de una de estas fuentes, y son
**demo intencional y documentada**:

| Fuente | Archivo | Qué genera |
|---|---|---|
| `DemoRemoteProvider` | `backend/app/providers/demo_remote.py` | Series NDVI / humedad / temperatura deterministas del predio demo |
| `MockOperationalProvider` | `backend/app/providers/mock_operational.py` | Historial de riego y fertilización del "sistema del socio" |
| `DemoClimateProvider` | `backend/app/providers/demo_climate.py` | Clima horario determinista (cuando Open-Meteo está apagado o en DEMO_MODE) |
| `terreno_service.compute_ambiente` | `backend/app/services/terreno_service.py` | NDVI / humedad / temperatura sintéticos de un polígono dibujado, cuando no hay proveedor satelital |
| `crop_profiles`, `_RULE_CATALOG`, `_PROVIDER_CATALOG` | `services/crop_profiles.py`, `automatizacion_service.py`, `configuracion_service.py` | Catálogos de dominio (pesos por cultivo, reglas de automatización, opciones de proveedor). Configuración, no datos de medición. |
| `seed_demo` | `scripts/seed_demo.py` | Carga la finca demo "Finca Demo Tabacalera BloomWatch RD" (tabaco, 84 ha, 24 zonas, 30 días). Ahora es **no-op fuera de `DEMO_MODE`** salvo `SEED_DEMO_TO_SUPABASE=true`. |

A partir de la Fase B, cada respuesta de la API con valores medidos
(`AmbienteTerreno`, `ZonaVerde`, y las que vengan) lleva un campo `origen:
MetaOrigen` que declara la fuente y su antigüedad; la UI lo muestra con el chip
`OriginTag` y el banner `DemoBanner` (Task 8).

## Hallazgos concretos

### 1. `ConnectionPlug` del sidebar — estado "Conectado" hardcodeado

`frontend/src/components/shell/Sidebar.tsx` pinta de forma fija:

> ● Conectado — sistema de riego
> Fuente: satelital + operativa

No está cableado a nada: afirma un enlace vivo con el sistema externo que hoy no
existe. **Decisión:** se cablea en la Task 8 al endpoint `/api/providers` (ya
existente, reporta `demo_mode` + el proveedor `remote` y `operational` activos),
de modo que el texto refleje si el feed operativo es el cliente HTTP real o el
mock, y la fuente liste los proveedores realmente activos. En DEMO_MODE dirá
"Modo demostración".

### 2. `SignalBars` — alturas de barras decorativas

`Sidebar.tsx`, array `[35, 60, 85, 100]`: son alturas CSS de una animación de
"barras de señal" junto al texto anterior. **Decisión:** se conserva. Es
decoración, no una métrica; una vez que el texto de arriba sea honesto, la
animación acompaña sin engañar.

### 3. Gráficos de `history/` y `prediction/`

`IrrigationChart.tsx`, `TrendChart.tsx`, `MoistureForecastChart.tsx`: los arrays
dentro de `datasets: [...]` son configuración de Chart.js (etiquetas, colores).
Los datos salen siempre de las props (`dias`, `series`, `prediccion`), que
vienen de los hooks de TanStack Query. **Decisión:** nada que cambiar.

### 4. `placeholder=` en formularios

`RegisterForm.tsx` (`+1 809 000 0000`), `ApproveDialog.tsx` (`Nombre y cargo`):
son atributos HTML `placeholder` de inputs, texto de ayuda legítimo. **Decisión:**
nada que cambiar.

## Qué se eliminó

Nada. No había datos basura que borrar. El único cambio de comportamiento de la
Fase B en este frente es el gating de `seed_demo` (ya no siembra fuera de
`DEMO_MODE`) y el cableado pendiente del `ConnectionPlug` en la Task 8.
