# Monitoreo de cultivos — spec compacto

Pantalla nueva `/monitoreo`. Preguntas ya resueltas en conversación:
- ESP32 → Render (relay `render_relay/` ya implementado por otro proceso, HMAC) → backend. No hay envío directo a Supabase.
- Forma aprobada: **detalle por dispositivo + contexto de cultivo** — se selecciona un "Sistema de riego {zona}", se ve toda su telemetría cruda + historial + umbrales, más el contexto agronómico de esa zona (EstadoZona, NDVI, recomendación activa). Franja compacta de estado de flota arriba.

## Reuso (evita reinventar)
- `device_registry.list_states()` / `demo_fleet(now)` — ya existe.
- `configuracion_service._devices(now)` ya construye exactamente la fila de flota (`DispositivoEstado`: device_id, zona_codigo, last_seen, bateria_pct, rssi, estado_bateria, calidad_senal, en_linea, origen). Se **promueve a público** (`device_status_list`, y `_device_model`→`device_status`) porque ahora dos servicios la usan; único call site interno se actualiza.
- `telemetry_service.config_for_device(device_id)` → `DeviceConfig` (umbrales aplicados + intervalo + low_power).
- `telemetry_service.latest_sensor_reading(zona_codigo)` → última lectura cruda.
- `historial_service.build_historial(predio_id, remote, operational, desde, hasta, zona_codigos=[codigo]).series` → historial NDVI/humedad/temp ya existente (Historial y Tendencias).
- `scada_service.get_zona_detalle(codigo, remote, operational, predio_id, now)` → `ZonaDetalle` (estado, ndvi, humedad, temp, último riego, dosis) — es el contexto de cultivo, ya construido.
- Recomendación activa: helper local (duplica el patrón ya usado en `riesgo_service._recomendacion_activa`, deliberado — son servicios independientes).

## Backend (nuevo, mínimo)
- `backend/app/models/monitoreo.py`: `FlotaDispositivos{predio_id, generado_en, dispositivos: list[DispositivoEstado]}`, `DispositivoDetalle{device_id, zona_codigo, nombre, estado: DispositivoEstado, config: DeviceConfig, ultima_lectura_sensor: LecturaRemota|None, historial: list[SeriePunto], contexto_cultivo: ZonaDetalle, recomendacion_activa_id: str|None, generado_en}`.
- `backend/app/services/monitoreo_service.py`: `build_flota(predio_id, now)`, `build_detalle(device_id, predio_id, remote, operational, now, dias=14)` (raises `DispositivoNotFound`).
- `backend/app/api/monitoreo.py`: `GET /api/predios/{predio_id}/dispositivos`, `GET /api/dispositivos/{device_id}/detalle?predio_id=&dias=`.
- Registrar router en `main.py` (aditivo, no tocar líneas de `render_telemetry_router`).
- Tests: composición/orden de flota, forma y rangos de detalle, 404 dispositivo desconocido, determinismo (mismo patrón que `test_riesgos.py`).

## Frontend
- Tipos nuevos en `lib/types.ts`: `DispositivoEstado`, `FlotaDispositivos`, `DispositivoDetalle`, `DeviceConfig`/`LocalThresholds` (reusar `ZonaDetalle`/`SeriePunto`/`LecturaRemota` ya existentes).
- `hooks/useMonitoreo.ts`: `useFlotaDispositivos(predioId)`, `useDispositivoDetalle(deviceId, predioId, dias)`.
- Componentes (`features/monitoreo/`): `FleetStatusStrip` (franja compacta, chip por dispositivo, click selecciona), `DeviceDetailPanel` (telemetría cruda + umbrales aplicados), `DeviceHistoryChart` (Line chart, mismo estilo que Historial/Riesgos), `CropContextCard` (EstadoZona + NDVI + link a recomendación activa), `MonitoreoPage` (orquestador bento, framer-motion stagger igual que RiskPage).
- Nav (`app/nav.ts`) + ruta (`App.tsx`), grupo "Inteligencia" junto a Riesgos.

## Proceso
Igual que Riesgos: subagentes para backend + capa de datos frontend (mecánico, ya especificado arriba con precisión); componentes visuales construidos a mano; verificación completa (tests + build); **un preliminar en Artifact**; esperar tu opinión antes de recompilar.
