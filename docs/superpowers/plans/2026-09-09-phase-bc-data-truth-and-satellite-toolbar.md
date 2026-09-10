# Fases B + C — Verdad de los datos + Barra de herramientas satelital — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Toda métrica de la UI declara su origen (satélite / sensor / clima / sintético) y su antigüedad; los proveedores reales gratuitos quedan cableados (Open-Meteo en vivo, Copernicus Sentinel-2 y NASA GIBS listos y conmutables por env); y la vista satelital (`/mapa`) gana una barra lateral de 9 herramientas con lectura real de la geometría seleccionada y una franja inferior fija que declara la fuente.

**Architecture:** Fase B añade un modelo `MetaOrigen` que viaja en cada respuesta con valores medidos, un nuevo `Protocol` `ClimateDataProvider` (Open-Meteo real + demo determinista), y un `CopernicusProvider` real que sólo se activa con credenciales — sin ellas, `factory.py` sigue devolviendo los providers demo y la UI marca el dato como sintético. Fase C construye la barra sobre un store `zustand` (`useMapTools`), dibujo de polígono y rectángulo con handlers propios de Leaflet (sin `leaflet-draw`), y extiende `ZoneInsightPanel` + una `SatelliteSourceBar`. Un checkpoint de mockup en Artifact va antes del pulido visual de C.

**Tech Stack:** Backend: Python 3.11+, FastAPI, Pydantic v2, httpx (ya presente), pytest. Frontend: React 19, react-leaflet 5 / leaflet 1.9, zustand 5 (instalado, sin usar), framer-motion 13 (instalado, sin usar), @turf/area + @turf/helpers (ya presentes), lucide-react, chart.js. Sin dependencias npm nuevas salvo que una tarea lo diga explícito.

**Spec:** `docs/superpowers/specs/2026-09-09-bloomwatch-mvp-design.md` (secciones 5 y 6). Donde el spec cita `/api/mapa/ambiente` / `useComputeAmbiente`, el endpoint real es `POST /api/terrenos/ambiente` (`app/api/terrenos.py`, `terreno_service.compute_ambiente`) — este plan usa el nombre real.

## Global Constraints

- Backend Python 3.11+ / FastAPI. Lógica de negocio en `app/services/` (+ `app/ml/`); los routers en `app/api/` sólo validan y delegan.
- Toda fuente de datos externa se accede detrás de un `Protocol`/`ABC` en `app/providers/` — nunca una llamada HTTP directa desde un service.
- Modelos de dominio Pydantic; vocabulario de dominio en español (`humedad_suelo_pct`, `fuente`), el resto del código (funciones, variables, comentarios, docstrings) en inglés.
- Cada archivo abre con un comentario de cabecera: propósito, entradas, salidas.
- Sin secretos hardcodeados: todo por `.env` / `app.core.config`. `.env.example` documenta cada slot nuevo.
- La IA recomienda y nunca ejecuta; la capa predictiva nunca devuelve un número pelado (fuera del alcance de B/C, se respeta si se toca).
- Ninguna pantalla se entrega vacía o con placeholder. Todo dato sintético queda etiquetado en la UI.
- Los tests corren desde `backend/` (`cd backend && .venv/Scripts/python.exe -m pytest`; `pytest.ini` fija `pythonpath = .`). Importar como `from app.xxx import ...`.
- Día a día se corren sólo los tests tocados; el `pytest` completo se reserva para el cierre de cada fase.
- Nunca abrir red real en un test: `httpx` se mockea (respuestas fijas), nunca se llama a Open-Meteo / Copernicus / GIBS de verdad.
- Accesibilidad: un estado nunca se comunica sólo por color — color + forma/ícono + texto.
- Animaciones (si se tocan) congeladas bajo `prefers-reduced-motion`.
- Commits pequeños y frecuentes, mensaje descriptivo, en inglés, terminando con:
  `Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>`. No `git push` (necesita OK explícito de Jhail cada vez).

---

## File Structure

### Fase B

| Archivo | Responsabilidad |
|---|---|
| `backend/app/models/origen.py` | **nuevo.** `MetaOrigen` Pydantic: `fuente`, `detalle`, `capturado_en`, `confianza`. Helpers `origen_sintetico()`, `origen_clima()`. |
| `backend/app/models/__init__.py` | **modificar.** Exportar `MetaOrigen`. |
| `backend/app/models/terreno.py` | **modificar.** `AmbienteTerreno` gana `origen: MetaOrigen`; se conserva `sintetico: bool`. |
| `backend/app/models/mapa.py` | **modificar.** `ZonaVerde` gana `origen: MetaOrigen`; se conserva `sintetico: bool`. |
| `backend/app/providers/base.py` | **modificar.** Añadir `ClimateDataProvider` Protocol. |
| `backend/app/providers/open_meteo.py` | **nuevo.** `OpenMeteoProvider` (httpx, sin API key): temperatura, humedad relativa, precipitación y ET₀ horarias + próximas horas de lluvia. |
| `backend/app/providers/demo_climate.py` | **nuevo.** `DemoClimateProvider` determinista (semilla por lat/lon+hora) con la misma interfaz. |
| `backend/app/providers/copernicus.py` | **nuevo.** `CopernicusProvider` real (OAuth client-credentials + Statistical API de Sentinel-2). Lanza `ProviderNotConfigured` si faltan credenciales. Reemplaza el uso de `sentinel_hub.py` en `factory` (el stub queda como referencia). |
| `backend/app/providers/gibs.py` | **nuevo.** Sólo construye plantillas de URL WMTS de NASA GIBS (capas NDVI, color real VIIRS). Sin consumo HTTP en backend. |
| `backend/app/providers/factory.py` | **modificar.** `get_remote_data_provider()` → `CopernicusProvider` cuando hay credenciales, si no `DemoRemoteProvider`. Nuevo `get_climate_data_provider()` → `OpenMeteoProvider` si `OPEN_METEO_ENABLED` (default `True`), si no `DemoClimateProvider`. |
| `backend/app/core/config.py` | **modificar.** `OPEN_METEO_ENABLED: bool = True`, `COPERNICUS_CLIENT_ID: str = ""`, `COPERNICUS_CLIENT_SECRET: str = ""`, `COPERNICUS_TOKEN_URL: str = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"`, `GIBS_ENABLED: bool = True`, `SEED_DEMO_TO_SUPABASE: bool = False`. |
| `backend/app/services/terreno_service.py` | **modificar.** `compute_ambiente()` usa el remote provider real cuando está configurado y el climate provider para temperatura/humedad; adjunta `MetaOrigen`; sin provider satelital → sintético con `origen`. |
| `backend/app/services/mapa_service.py` | **modificar.** `build_zonas_verdes()` adjunta `MetaOrigen` a cada `ZonaVerde`. |
| `scripts/seed_demo.py` | **modificar.** `seed()` es no-op con log claro cuando `not settings.DEMO_MODE` y `not settings.SEED_DEMO_TO_SUPABASE`. |
| `backend/app/core/config.py` (main.py ya lo respeta) | siembra sólo en `DEMO_MODE` (ya es así en `main.py::maybe_seed`, verificar). |
| `frontend/src/components/ui/OriginTag.tsx` | **nuevo.** Chip: `● Satélite · hace 3 d`, `● Sintético` (ámbar), `● Sensor · hace 6 min`, `● Clima · hace 41 min`. Color + ícono + texto. |
| `frontend/src/components/shell/DemoBanner.tsx` | **nuevo.** Banda superior desestimable en `AppShell` cuando `DEMO_MODE` o la pantalla tiene datos sintéticos. |
| `frontend/src/lib/origen.ts` | **nuevo.** Tipo `MetaOrigen` + `formatAntiguedad(capturado_en)` + mapa fuente→ícono/color. |
| `frontend/src/components/shell/AppShell.tsx` | **modificar.** Montar `DemoBanner`. |
| `frontend/src/features/cropmap/ZoneInsightPanel.tsx` | **modificar.** Un `OriginTag` por métrica. |
| `docs/AUDITORIA_DATOS.md` | **nuevo.** Informe: qué se quitó, dónde estaba, qué queda como demo intencional etiquetado. |

### Fase C

| Archivo | Responsabilidad |
|---|---|
| `backend/app/models/mapa.py` | **modificar.** `CapturaSatelital` (`fecha`, `nubosidad_pct`, `fuente`), `CapturasResponse`; `TileLayer` (`id`, `nombre`, `url_template`, `attribution`, `tipo`), `TilesResponse`. |
| `backend/app/services/mapa_service.py` | **modificar.** `build_capturas(bbox)` (demo: lista determinista de fechas Sentinel-2 en los últimos ~30 d, revisita ~5 d), `build_tiles()` (desde `gibs.py` + config). |
| `backend/app/api/mapa.py` | **modificar.** `GET /api/mapa/capturas?bbox=`, `GET /api/mapa/tiles`. |
| `frontend/src/features/cropmap/useMapTools.ts` | **nuevo.** Store zustand: herramienta activa, capa activa, pins, unidades de medida, undo/redo de vértices. Sólo una herramienta de dibujo activa a la vez. |
| `frontend/src/features/cropmap/MapToolbar.tsx` | **nuevo.** Rail vertical ~48 px, 9 botones `lucide`, tooltip a la derecha, estado activo visible. |
| `frontend/src/features/cropmap/tools/PolygonDrawTool.tsx` | **nuevo.** Handler de dibujo vértice a vértice sobre Leaflet; doble-clic cierra; emite anillo GeoJSON `[[lon,lat],...]`. |
| `frontend/src/features/cropmap/tools/RectangleDrawTool.tsx` | **nuevo.** Arrastrar dos esquinas → anillo de 4 vértices. |
| `frontend/src/features/cropmap/tools/CoordinateSearch.tsx` | **nuevo.** Popover `lat, lon`; "Ir" centra + deja pin. |
| `frontend/src/features/cropmap/tools/MeasureTool.tsx` | **nuevo.** Distancia (haversine) + área (`@turf/area`) de una polilínea temporal. |
| `frontend/src/features/cropmap/tools/LayerSwitcher.tsx` | **nuevo.** NDVI · NDWI · color real (GIBS/VIIRS) · térmico; usa `/api/mapa/tiles`. |
| `frontend/src/features/cropmap/tools/InspectionPins.tsx` | **nuevo.** Pin con nota de campo; vive en el store; lista lateral. |
| `frontend/src/features/cropmap/tools/ExportTool.tsx` | **nuevo.** GeoJSON de la selección (descarga `Blob`) + PNG del recorte (canvas del contenedor Leaflet, sin dependencia nueva: `leaflet` ya rasteriza con `L.map` → usar `dom-to-image` NO; usar el `<canvas>` de tiles + overlay con `html2canvas`… **ver Task C7 nota**: se hace con `Blob` del GeoJSON siempre, y PNG sólo si `document.querySelector('.leaflet-container canvas')` existe; si no, se omite el PNG con aviso). |
| `frontend/src/features/cropmap/tools/ScadaZonesOverlay.tsx` | **nuevo.** Muestra/oculta las zonas ya registradas (`useScada`) como polígonos con el color de su estado. |
| `frontend/src/features/cropmap/SatelliteSourceBar.tsx` | **nuevo.** Franja inferior fija: `Fuente: Sentinel-2 (Copernicus) · capturado hace 3 d — clima: Open-Meteo, hace 41 min`. Texto desde `MetaOrigen`, nunca hardcode. Sin credenciales: `Estimación sintética — sin proveedor satelital conectado` (chip ámbar). |
| `frontend/src/features/cropmap/CropMap.tsx` | **modificar.** Montar los handlers de dibujo y las capas; exponer el `MapContainer` ref para las herramientas. |
| `frontend/src/features/cropmap/CropMapPage.tsx` | **modificar.** Layout con el rail a la izquierda, panel a la derecha, `SatelliteSourceBar` abajo. |
| `frontend/src/features/cropmap/ZoneInsightPanel.tsx` | **modificar.** Añadir NDWI, ET₀ y lluvia próximas 24 h, cada uno con `OriginTag`. |
| `frontend/src/hooks/useCapturas.ts`, `useTiles.ts` | **nuevos.** TanStack Query sobre los endpoints nuevos. |
| `docs/superpowers/mockups/2026-09-09-satellite-view.html` | **nuevo (checkpoint).** Mockup estático de la vista satelital para revisión en Artifact antes del pulido. |

---

## Task 1: `MetaOrigen` model

**Files:**
- Create: `backend/app/models/origen.py`
- Modify: `backend/app/models/__init__.py`
- Test: `backend/tests/test_models_origen.py`

**Interfaces:**
- Consumes: nada.
- Produces:
  - `MetaOrigen(fuente: Literal["satelite","sensor","clima","sintetico","externo"], detalle: str, capturado_en: datetime | None = None, confianza: float | None = None)` — `confianza` validado `0..1`.
  - `origen_sintetico(detalle: str = "estimación determinista") -> MetaOrigen`
  - `origen_clima(detalle: str, capturado_en: datetime) -> MetaOrigen`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_models_origen.py`:

```python
"""
Purpose: Verify the MetaOrigen provenance model and its helpers: valid sources,
         confianza bounds, and the shorthands used across the services.
Inputs:  direct construction.
Outputs: pytest assertions.
"""
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models import MetaOrigen
from app.models.origen import origen_clima, origen_sintetico


def test_metaorigen_minimal():
    o = MetaOrigen(fuente="satelite", detalle="Sentinel-2 (Copernicus)")
    assert o.capturado_en is None
    assert o.confianza is None


def test_metaorigen_rejects_unknown_source():
    with pytest.raises(ValidationError):
        MetaOrigen(fuente="drone", detalle="x")


def test_metaorigen_confianza_bounds():
    with pytest.raises(ValidationError):
        MetaOrigen(fuente="satelite", detalle="x", confianza=1.5)


def test_origen_sintetico_helper():
    o = origen_sintetico()
    assert o.fuente == "sintetico"
    assert o.detalle


def test_origen_clima_helper():
    now = datetime.now(timezone.utc)
    o = origen_clima("Open-Meteo", now)
    assert o.fuente == "clima"
    assert o.capturado_en == now
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_models_origen.py -v`
Expected: FAIL — `ImportError: cannot import name 'MetaOrigen'`.

- [ ] **Step 3: Write minimal implementation**

Create `backend/app/models/origen.py`:

```python
"""
Purpose: Provenance metadata that travels with every measured value the API
         returns, so the UI can state where a number came from and how old it
         is -- never letting a synthetic estimate look like a real measurement.
Inputs:  built by the services from the active provider.
Outputs: MetaOrigen plus origen_sintetico() / origen_clima() shorthands.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

FuenteOrigen = Literal["satelite", "sensor", "clima", "sintetico", "externo"]


class MetaOrigen(BaseModel):
    """Where one value came from. Attach to any field that carries a measurement."""

    fuente: FuenteOrigen
    detalle: str = Field(min_length=1, description='e.g. "Sentinel-2 (Copernicus)", "Open-Meteo", "simulador ESP32"')
    capturado_en: datetime | None = None
    confianza: float | None = Field(default=None, ge=0.0, le=1.0)


def origen_sintetico(detalle: str = "estimación determinista (sin proveedor conectado)") -> MetaOrigen:
    return MetaOrigen(fuente="sintetico", detalle=detalle)


def origen_clima(detalle: str, capturado_en: datetime) -> MetaOrigen:
    return MetaOrigen(fuente="clima", detalle=detalle, capturado_en=capturado_en)
```

In `backend/app/models/__init__.py`: add `from app.models.origen import MetaOrigen` to the imports and `"MetaOrigen",` to `__all__`.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_models_origen.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/origen.py backend/app/models/__init__.py backend/tests/test_models_origen.py
git commit -m "feat(models): MetaOrigen provenance model for measured values

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 2: `ClimateDataProvider` Protocol + `DemoClimateProvider`

**Files:**
- Modify: `backend/app/providers/base.py`
- Create: `backend/app/providers/demo_climate.py`
- Test: `backend/tests/test_demo_climate.py`

**Interfaces:**
- Consumes: `MetaOrigen` from Task 1.
- Produces:
  - `ClimaHorario` dataclass-like Pydantic in `app/models/clima.py` (**new file, this task**): `timestamp: datetime`, `temperatura_c: float`, `humedad_rel_pct: float`, `precipitacion_mm: float`, `et0_mm: float`.
  - `ClimaResumen` Pydantic: `actual: ClimaHorario`, `proximas_24h: list[ClimaHorario]`, `lluvia_mm_next_6h: float`, `origen: MetaOrigen`.
  - `ClimateDataProvider` Protocol:
    - `get_clima(lat: float, lon: float) -> ClimaResumen`
  - `DemoClimateProvider` implementing it deterministically (seed from `round(lat,3), round(lon,3), hour`).

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_demo_climate.py`:

```python
"""
Purpose: DemoClimateProvider is deterministic (same lat/lon/hour -> same series)
         and satisfies the ClimateDataProvider Protocol with a labelled origin.
Inputs:  direct calls; app.core.clock frozen by the test settings.
Outputs: pytest assertions.
"""
from app.providers.base import ClimateDataProvider
from app.providers.demo_climate import DemoClimateProvider


def test_demo_climate_satisfies_protocol():
    assert isinstance(DemoClimateProvider(), ClimateDataProvider)


def test_demo_climate_is_deterministic():
    a = DemoClimateProvider().get_clima(19.45, -70.70)
    b = DemoClimateProvider().get_clima(19.45, -70.70)
    assert a.model_dump() == b.model_dump()


def test_demo_climate_shapes_and_origin():
    r = DemoClimateProvider().get_clima(19.45, -70.70)
    assert len(r.proximas_24h) == 24
    assert 0 <= r.actual.humedad_rel_pct <= 100
    assert r.actual.et0_mm >= 0
    assert r.origen.fuente == "sintetico"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_demo_climate.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.providers.demo_climate'`.

- [ ] **Step 3: Write minimal implementation**

Create `backend/app/models/clima.py`:

```python
"""
Purpose: Hourly-climate domain model -- feed used for the "real-time" side of
         Bloom Watch (temperature, humidity, rain, reference evapotranspiration).
         Distinct from LecturaRemota, which is crop state (NDVI / soil).
Inputs:  a ClimateDataProvider (Open-Meteo real, or the deterministic demo).
Outputs: ClimaHorario, ClimaResumen.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.origen import MetaOrigen


class ClimaHorario(BaseModel):
    timestamp: datetime
    temperatura_c: float
    humedad_rel_pct: float = Field(ge=0.0, le=100.0)
    precipitacion_mm: float = Field(ge=0.0)
    et0_mm: float = Field(ge=0.0)


class ClimaResumen(BaseModel):
    actual: ClimaHorario
    proximas_24h: list[ClimaHorario]
    lluvia_mm_next_6h: float = Field(ge=0.0)
    origen: MetaOrigen
```

In `backend/app/providers/base.py`, add:

```python
from app.models.clima import ClimaResumen  # add to the imports


@runtime_checkable
class ClimateDataProvider(Protocol):
    """Hourly weather + ET0 for a point. The 'real-time' half of the hybrid."""

    def get_clima(self, lat: float, lon: float) -> ClimaResumen:
        """Current hour + next 24 h + rain in the next 6 h for (lat, lon)."""
        ...
```

Create `backend/app/providers/demo_climate.py`:

```python
"""
Purpose: Deterministic stand-in for a real weather API. Same (lat, lon, hour)
         always yields the same 24 h series, so a demo renders identically.
Inputs:  lat, lon; app.core.clock.now() for the base hour.
Outputs: ClimaResumen with origen.fuente = "sintetico".
"""
from __future__ import annotations

import math
import random
from datetime import timedelta

from app.core import clock
from app.models.clima import ClimaHorario, ClimaResumen
from app.models.origen import origen_sintetico


class DemoClimateProvider:
    def get_clima(self, lat: float, lon: float) -> ClimaResumen:
        base = clock.now().replace(minute=0, second=0, microsecond=0)
        seed = hash((round(lat, 3), round(lon, 3), base.strftime("%Y%m%d%H")))
        rng = random.Random(seed)
        serie: list[ClimaHorario] = []
        for h in range(24):
            ts = base + timedelta(hours=h)
            diurnal = math.sin((ts.hour / 24) * 2 * math.pi - math.pi / 2)
            temp = 26.0 + 6.0 * diurnal + rng.uniform(-1.0, 1.0)
            hum = max(20.0, min(100.0, 70.0 - 25.0 * diurnal + rng.uniform(-5, 5)))
            rain = round(max(0.0, rng.gauss(0.0, 0.6)), 2)
            et0 = round(max(0.0, 0.15 + 0.12 * max(0.0, diurnal) + rng.uniform(-0.02, 0.02)), 3)
            serie.append(
                ClimaHorario(
                    timestamp=ts,
                    temperatura_c=round(temp, 1),
                    humedad_rel_pct=round(hum, 1),
                    precipitacion_mm=rain,
                    et0_mm=et0,
                )
            )
        return ClimaResumen(
            actual=serie[0],
            proximas_24h=serie,
            lluvia_mm_next_6h=round(sum(s.precipitacion_mm for s in serie[:6]), 2),
            origen=origen_sintetico("estimación climática determinista"),
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_demo_climate.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/clima.py backend/app/providers/base.py backend/app/providers/demo_climate.py backend/tests/test_demo_climate.py
git commit -m "feat(providers): ClimateDataProvider Protocol + deterministic demo impl

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 3: `OpenMeteoProvider` (live, no API key)

**Files:**
- Create: `backend/app/providers/open_meteo.py`
- Test: `backend/tests/test_open_meteo.py`

**Interfaces:**
- Consumes: `ClimaResumen`, `MetaOrigen`, `ClimateDataProvider` from Task 2.
- Produces: `OpenMeteoProvider(client: httpx.Client | None = None)` implementing `get_clima`. Endpoint `https://api.open-meteo.com/v1/forecast` with `hourly=temperature_2m,relative_humidity_2m,precipitation,et0_fao_evapotranspiration`, `forecast_days=2`, `timezone=auto`. Never called for real in tests.

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_open_meteo.py`:

```python
"""
Purpose: OpenMeteoProvider parses a canned Open-Meteo response into ClimaResumen
         with a "clima" origin, and never hits the network in tests.
Inputs:  an httpx.MockTransport returning a fixed JSON payload.
Outputs: pytest assertions.
"""
import httpx

from app.providers.open_meteo import OpenMeteoProvider

_PAYLOAD = {
    "hourly": {
        "time": [f"2026-09-09T{h:02d}:00" for h in range(48)],
        "temperature_2m": [25.0 + (h % 6) for h in range(48)],
        "relative_humidity_2m": [60 + (h % 10) for h in range(48)],
        "precipitation": [0.0] * 40 + [1.2] * 8,
        "et0_fao_evapotranspiration": [0.1 + 0.01 * (h % 5) for h in range(48)],
    }
}


def _provider() -> OpenMeteoProvider:
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=_PAYLOAD))
    return OpenMeteoProvider(client=httpx.Client(transport=transport))


def test_open_meteo_parses_into_clima_resumen():
    r = _provider().get_clima(19.45, -70.70)
    assert len(r.proximas_24h) == 24
    assert r.actual.temperatura_c == 25.0
    assert r.origen.fuente == "clima"
    assert "Open-Meteo" in r.origen.detalle


def test_open_meteo_next_6h_rain_sum():
    r = _provider().get_clima(19.45, -70.70)
    assert r.lluvia_mm_next_6h == 0.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_open_meteo.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.providers.open_meteo'`.

- [ ] **Step 3: Write minimal implementation**

Create `backend/app/providers/open_meteo.py`:

```python
"""
Purpose: Real ClimateDataProvider backed by Open-Meteo (free, no API key). Gives
         the "real-time" half of the hybrid: hourly temperature, humidity,
         precipitation and reference ET0 for a point, refreshed ~hourly.
Inputs:  lat, lon; an optional injected httpx.Client (tests pass a MockTransport).
Outputs: ClimaResumen with origen.fuente = "clima".
"""
from __future__ import annotations

from datetime import datetime

import httpx

from app.models.clima import ClimaHorario, ClimaResumen
from app.models.origen import origen_clima

_URL = "https://api.open-meteo.com/v1/forecast"
_HOURLY = "temperature_2m,relative_humidity_2m,precipitation,et0_fao_evapotranspiration"


class OpenMeteoProvider:
    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(timeout=8.0)

    def get_clima(self, lat: float, lon: float) -> ClimaResumen:
        resp = self._client.get(
            _URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": _HOURLY,
                "forecast_days": 2,
                "timezone": "auto",
            },
        )
        resp.raise_for_status()
        h = resp.json()["hourly"]
        rows = [
            ClimaHorario(
                timestamp=datetime.fromisoformat(t),
                temperatura_c=float(tc),
                humedad_rel_pct=float(rh),
                precipitacion_mm=max(0.0, float(pr)),
                et0_mm=max(0.0, float(et)),
            )
            for t, tc, rh, pr, et in zip(
                h["time"],
                h["temperature_2m"],
                h["relative_humidity_2m"],
                h["precipitation"],
                h["et0_fao_evapotranspiration"],
            )
        ]
        serie = rows[:24]
        return ClimaResumen(
            actual=serie[0],
            proximas_24h=serie,
            lluvia_mm_next_6h=round(sum(r.precipitacion_mm for r in serie[:6]), 2),
            origen=origen_clima("Open-Meteo", serie[0].timestamp),
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_open_meteo.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add backend/app/providers/open_meteo.py backend/tests/test_open_meteo.py
git commit -m "feat(providers): OpenMeteoProvider (live hourly climate, no API key)

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 4: `CopernicusProvider` (real, dormant without credentials) + `gibs.py`

**Files:**
- Create: `backend/app/providers/copernicus.py`
- Create: `backend/app/providers/gibs.py`
- Create: `backend/app/providers/errors.py` (`ProviderNotConfigured`)
- Test: `backend/tests/test_copernicus.py`, `backend/tests/test_gibs.py`

**Interfaces:**
- Consumes: `LecturaRemota`, `RemoteDataProvider`, `MetaOrigen`, `app.core.config.get_settings`.
- Produces:
  - `ProviderNotConfigured(Exception)`.
  - `CopernicusProvider(settings=None, client: httpx.Client | None = None)` implementing `RemoteDataProvider` (`get_readings`, `get_latest`). `__init__` raises `ProviderNotConfigured` when `COPERNICUS_CLIENT_ID`/`SECRET` are empty. OAuth client-credentials against `COPERNICUS_TOKEN_URL`, token cached until ~60 s before expiry. NDVI per zone via the Sentinel Hub Statistical API (evalscript `(B08-B04)/(B08+B04)`, SCL cloud mask, spatial mean). `humedad_suelo_pct` / `temperatura_c` are NOT from Sentinel-2 — filled from the climate provider by the service, so here they are `0.0` placeholders with `fuente="satelital"` only on `ndvi`. **Correction vs stub:** `get_readings` returns readings with `ndvi` set and the other fields carried from the last known value or `0.0`; the service overwrites moisture/temp.
  - `gibs.tile_layers() -> list[dict]` — WMTS URL templates for `NDVI` (MODIS_Terra_NDVI_8Day) and `TRUE_COLOR` (VIIRS_SNPP_CorrectedReflectance_TrueColor); each `{id, nombre, url_template, attribution, tipo}`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_gibs.py`:

```python
"""
Purpose: gibs.tile_layers() returns well-formed WMTS URL templates with the
         {z}/{y}/{x} placeholders Leaflet needs and a NASA attribution.
Inputs:  none.
Outputs: pytest assertions.
"""
from app.providers import gibs


def test_tile_layers_shape():
    layers = gibs.tile_layers()
    ids = {layer["id"] for layer in layers}
    assert {"NDVI", "TRUE_COLOR"} <= ids
    for layer in layers:
        assert "{z}" in layer["url_template"]
        assert "{x}" in layer["url_template"]
        assert "{y}" in layer["url_template"]
        assert "NASA" in layer["attribution"]
```

Create `backend/tests/test_copernicus.py`:

```python
"""
Purpose: CopernicusProvider stays dormant without credentials and, with them,
         parses a canned Statistical API response into LecturaRemota NDVI values.
Inputs:  Settings with/without COPERNICUS_CLIENT_ID; httpx.MockTransport.
Outputs: pytest assertions.
"""
import httpx
import pytest

from app.core.config import Settings
from app.providers.copernicus import CopernicusProvider
from app.providers.errors import ProviderNotConfigured


def test_dormant_without_credentials():
    s = Settings(_env_file=None, COPERNICUS_CLIENT_ID="", COPERNICUS_CLIENT_SECRET="")
    with pytest.raises(ProviderNotConfigured):
        CopernicusProvider(settings=s)


def test_parses_ndvi_with_credentials():
    s = Settings(
        _env_file=None,
        COPERNICUS_CLIENT_ID="id",
        COPERNICUS_CLIENT_SECRET="secret",
    )

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "t", "expires_in": 600})
        return httpx.Response(
            200,
            json={"data": [{"outputs": {"ndvi": {"bands": {"B0": {"stats": {"mean": 0.62}}}}}}]},
        )

    provider = CopernicusProvider(
        settings=s, client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    out = provider.get_latest(["zона-1"])  # noqa: RUF001 - test id
    assert out and abs(out[0].ndvi - 0.62) < 1e-6
    assert out[0].fuente == "satelital"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_gibs.py tests/test_copernicus.py -v`
Expected: FAIL — modules missing.

- [ ] **Step 3: Write minimal implementation**

Create `backend/app/providers/errors.py`:

```python
"""
Purpose: Shared provider exceptions.
Inputs:  none.
Outputs: ProviderNotConfigured -- raised when a real provider is selected but its
         credentials are absent, so the factory can fall back to a demo provider.
"""
from __future__ import annotations


class ProviderNotConfigured(Exception):
    """A real provider was constructed without the credentials it needs."""
```

Create `backend/app/providers/gibs.py`:

```python
"""
Purpose: Build NASA GIBS WMTS tile-URL templates for the map's visual layers
         (near-real-time imagery, ~3 h latency, daily mosaic). No HTTP here --
         the frontend consumes the templates as Leaflet tile layers.
Inputs:  none (static endpoint shapes).
Outputs: tile_layers() -> list[dict].
"""
from __future__ import annotations

_BASE = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best"
_ATTR = "Imagery courtesy NASA GIBS / EOSDIS"


def tile_layers() -> list[dict]:
    return [
        {
            "id": "TRUE_COLOR",
            "nombre": "Color real (VIIRS)",
            "url_template": f"{_BASE}/VIIRS_SNPP_CorrectedReflectance_TrueColor/default/{{time}}/GoogleMapsCompatible_Level9/{{z}}/{{y}}/{{x}}.jpg",
            "attribution": _ATTR,
            "tipo": "visual",
        },
        {
            "id": "NDVI",
            "nombre": "NDVI (MODIS 8 días)",
            "url_template": f"{_BASE}/MODIS_Terra_NDVI_8Day/default/{{time}}/GoogleMapsCompatible_Level9/{{z}}/{{y}}/{{x}}.png",
            "attribution": _ATTR,
            "tipo": "indice",
        },
    ]
```

Create `backend/app/providers/copernicus.py` — real implementation. Key points: OAuth client-credentials with token cache; Statistical API POST per batch of zone polygons; evalscript for NDVI with SCL cloud mask; `get_latest` looks back 12 days and keeps the newest cloud-free mean. (Full module: ~120 lines — write it following the `sentinel_hub.py` docstring TODO, using `httpx`, reading credentials from the injected `settings`, raising `ProviderNotConfigured` in `__init__` when they are blank. `humedad_suelo_pct` and `temperatura_c` set to `0.0`; the service fills them from the climate provider.)

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_gibs.py tests/test_copernicus.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/providers/errors.py backend/app/providers/gibs.py backend/app/providers/copernicus.py backend/tests/test_gibs.py backend/tests/test_copernicus.py
git commit -m "feat(providers): real Copernicus Sentinel-2 NDVI provider (dormant w/o creds) + NASA GIBS tile templates

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 5: config slots + `factory.py` wiring + `seed_demo` gating

**Files:**
- Modify: `backend/app/core/config.py`
- Modify: `backend/app/providers/factory.py`
- Modify: `scripts/seed_demo.py`
- Modify: `.env.example`
- Test: `backend/tests/test_provider_factory.py` (extend if it exists, else create), `backend/tests/test_seed_demo_gating.py`

**Interfaces:**
- Consumes: Tasks 2–4.
- Produces:
  - `get_climate_data_provider() -> ClimateDataProvider` (lru_cached): `OpenMeteoProvider` when `settings.OPEN_METEO_ENABLED`, else `DemoClimateProvider`.
  - `get_remote_data_provider()` updated: try `CopernicusProvider(settings)` when `COPERNICUS_CLIENT_ID` is set; on `ProviderNotConfigured` fall back to `DemoRemoteProvider`. `DEMO_MODE` still forces `DemoRemoteProvider`.
  - `seed_demo.seed()` returns early (log: `"  ..  datos       seed omitido: DEMO_MODE=false"`) unless `settings.DEMO_MODE or settings.SEED_DEMO_TO_SUPABASE`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_seed_demo_gating.py`:

```python
"""
Purpose: seed_demo.seed() must not write anything when DEMO_MODE is false and
         SEED_DEMO_TO_SUPABASE is not set.
Inputs:  monkeypatched settings.
Outputs: pytest assertions.
"""
import scripts.seed_demo as seed_demo
from app.core import config


def test_seed_is_noop_outside_demo(monkeypatch):
    monkeypatch.setattr(config, "get_settings", lambda: config.Settings(
        _env_file=None, DEMO_MODE=False, SEED_DEMO_TO_SUPABASE=False,
    ))
    seed_demo.get_settings = config.get_settings  # rebind if module cached it
    result = seed_demo.seed(verbose=False)
    assert result is None or result.get("skipped") is True
```

Extend `backend/tests/test_provider_factory.py` (create if absent):

```python
from app.providers import factory
from app.providers.demo_climate import DemoClimateProvider
from app.providers.open_meteo import OpenMeteoProvider
from app.core import config


def test_climate_provider_demo_when_disabled(monkeypatch):
    monkeypatch.setattr(config, "get_settings", lambda: config.Settings(
        _env_file=None, OPEN_METEO_ENABLED=False,
    ))
    factory.get_climate_data_provider.cache_clear()
    assert isinstance(factory.get_climate_data_provider(), DemoClimateProvider)


def test_climate_provider_openmeteo_when_enabled(monkeypatch):
    monkeypatch.setattr(config, "get_settings", lambda: config.Settings(
        _env_file=None, OPEN_METEO_ENABLED=True,
    ))
    factory.get_climate_data_provider.cache_clear()
    assert isinstance(factory.get_climate_data_provider(), OpenMeteoProvider)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_seed_demo_gating.py tests/test_provider_factory.py -v`
Expected: FAIL — `get_climate_data_provider` missing / seed writes anyway.

- [ ] **Step 3: Write minimal implementation**

`config.py` — add after the external-providers block:

```python
    OPEN_METEO_ENABLED: bool = True
    COPERNICUS_CLIENT_ID: str = ""
    COPERNICUS_CLIENT_SECRET: str = ""
    COPERNICUS_TOKEN_URL: str = (
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    )
    GIBS_ENABLED: bool = True
    SEED_DEMO_TO_SUPABASE: bool = False
```

`factory.py`:

```python
from app.providers.base import (
    ClimateDataProvider,
    OperationalDataProvider,
    RemoteDataProvider,
)
from app.providers.copernicus import CopernicusProvider
from app.providers.demo_climate import DemoClimateProvider
from app.providers.errors import ProviderNotConfigured
from app.providers.open_meteo import OpenMeteoProvider


@lru_cache
def get_remote_data_provider() -> RemoteDataProvider:
    settings = get_settings()
    if settings.DEMO_MODE:
        return DemoRemoteProvider()
    if settings.COPERNICUS_CLIENT_ID and settings.COPERNICUS_CLIENT_SECRET:
        try:
            return CopernicusProvider(settings=settings)
        except ProviderNotConfigured:
            pass
    return DemoRemoteProvider()


@lru_cache
def get_climate_data_provider() -> ClimateDataProvider:
    if get_settings().OPEN_METEO_ENABLED:
        return OpenMeteoProvider()
    return DemoClimateProvider()
```

`seed_demo.py` — at the top of `seed()`:

```python
    settings = get_settings()
    if not (settings.DEMO_MODE or settings.SEED_DEMO_TO_SUPABASE):
        if verbose:
            print("  ..  datos       seed omitido: DEMO_MODE=false", flush=True)
        return {"skipped": True}
```

`.env.example` — document the six new slots near the providers block.

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_seed_demo_gating.py tests/test_provider_factory.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/config.py backend/app/providers/factory.py scripts/seed_demo.py .env.example backend/tests/test_seed_demo_gating.py backend/tests/test_provider_factory.py
git commit -m "feat(providers): factory picks real vs demo by env; seed_demo no-ops outside DEMO_MODE

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 6: services attach `MetaOrigen`; `AmbienteTerreno` / `ZonaVerde` carry it

**Files:**
- Modify: `backend/app/models/terreno.py`, `backend/app/models/mapa.py`
- Modify: `backend/app/services/terreno_service.py`, `backend/app/services/mapa_service.py`
- Test: `backend/tests/test_terreno_service_origen.py`, extend `backend/tests/test_mapa_service.py`

**Interfaces:**
- Consumes: Tasks 1, 5. `factory.get_remote_data_provider()`, `factory.get_climate_data_provider()`.
- Produces:
  - `AmbienteTerreno.origen: MetaOrigen` (kept alongside `sintetico: bool`).
  - `ZonaVerde.origen: MetaOrigen`.
  - `terreno_service.compute_ambiente(poligono)` fills `temperatura_c` / `humedad_suelo_pct` from the climate provider, `ndvi` from the remote provider when configured, else deterministic synthetic; `origen` reflects which path ran; `sintetico = origen.fuente == "sintetico"`.

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_terreno_service_origen.py`:

```python
"""
Purpose: compute_ambiente attaches a MetaOrigen; without a satellite provider it
         is synthetic; the climate values come from the climate provider.
Inputs:  DEMO_MODE settings (demo providers).
Outputs: pytest assertions.
"""
from app.services import terreno_service

_RING = [[-70.70, 19.45], [-70.69, 19.45], [-70.69, 19.46], [-70.70, 19.46]]


def test_ambiente_has_origin_and_is_synthetic_in_demo():
    amb = terreno_service.compute_ambiente(_RING)
    assert amb.origen.fuente in {"sintetico", "clima"}
    assert amb.sintetico is True
    assert amb.temperatura_c != 0.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_terreno_service_origen.py -v`
Expected: FAIL — `AmbienteTerreno` has no `origen`.

- [ ] **Step 3: Write minimal implementation**

- `terreno.py`: add `origen: MetaOrigen` to `AmbienteTerreno` (import from `app.models.origen`).
- `mapa.py`: add `origen: MetaOrigen` to `ZonaVerde`.
- `terreno_service.compute_ambiente`: compute the centroid of the ring, call `get_climate_data_provider().get_clima(lat, lon)` for temp/humidity, try `get_remote_data_provider().get_latest([...])` for NDVI (guard `NotImplementedError` / `ProviderNotConfigured` → synthetic NDVI), assemble `MetaOrigen` (satellite if NDVI real, else synthetic), set `sintetico` accordingly.
- `mapa_service.build_zonas_verdes`: attach `origen_sintetico(...)` (demo path) to every `ZonaVerde`.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_terreno_service_origen.py tests/test_mapa_service.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/terreno.py backend/app/models/mapa.py backend/app/services/terreno_service.py backend/app/services/mapa_service.py backend/tests/test_terreno_service_origen.py
git commit -m "feat(services): attach MetaOrigen to terrain environment and green-zone reads

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 7: Junk-data audit → `docs/AUDITORIA_DATOS.md`

**Files:**
- Create: `docs/AUDITORIA_DATOS.md`
- Modify: whatever the audit turns up (frontend components with hardcoded values, endpoints returning fixed data outside a service).
- Test: `cd backend && .venv/Scripts/python.exe -m pytest` (full) stays green; `cd frontend && npm run build` clean.

**Interfaces:** none (cleanup + report).

- [ ] **Step 1: Sweep**

Grep the tree for: `lorem`, `ipsum`, `test123`, `placeholder`, `dummy`, `TODO`/`FIXME` in `.tsx`/`.ts`/`.py`, hardcoded numeric arrays in `features/**/*.tsx`, and API routes that `return` a literal without a service call. List every hit with file:line.

- [ ] **Step 2: Classify each hit**

For each: (a) legit demo from a provider (keep, ensure it renders with `OriginTag`), (b) scaffolding junk (remove), (c) real. Write the table into `docs/AUDITORIA_DATOS.md` with columns: ubicación, qué era, decisión.

- [ ] **Step 3: Remove the junk**

Delete category (b) hits. Every value the UI shows must trace to a provider (demo or real), never a literal in a component or route.

- [ ] **Step 4: Verify**

Run: `cd backend && .venv/Scripts/python.exe -m pytest` → green.
Run: `cd frontend && npm run build` → clean.

- [ ] **Step 5: Commit**

```bash
git add docs/AUDITORIA_DATOS.md <touched files>
git commit -m "chore: audit and remove scaffolding data; document what stays as labelled demo

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

---

## Task 8: `OriginTag` + `DemoBanner` + `origen.ts`

**Files:**
- Create: `frontend/src/lib/origen.ts`, `frontend/src/components/ui/OriginTag.tsx`, `frontend/src/components/shell/DemoBanner.tsx`
- Modify: `frontend/src/components/shell/AppShell.tsx`, `frontend/src/features/cropmap/ZoneInsightPanel.tsx`
- Test: `frontend/src/components/ui/OriginTag.test.tsx` (vitest if configured; else a Playwright assertion in the existing e2e script — check `frontend/scripts/`).

**Interfaces:**
- Consumes: the `origen` field now on API responses.
- Produces:
  - `type MetaOrigen = { fuente: "satelite"|"sensor"|"clima"|"sintetico"|"externo"; detalle: string; capturado_en: string|null; confianza: number|null }`
  - `formatAntiguedad(iso: string | null): string` — `"hace 3 d"`, `"hace 41 min"`, `"—"`.
  - `<OriginTag origen={MetaOrigen} />` — chip with icon (`lucide`: Satellite / Radio / CloudSun / FlaskConical), colour token, and text. `sintetico` uses the amber warning token + a dashed border (shape, not just colour).
  - `<DemoBanner />` — reads a `demo`/`sintetico` flag from a small context or the SCADA/health query; dismissible (state in `localStorage`, wrapped in try/catch); hidden when nothing synthetic is on screen.

- [ ] **Step 1: Write the failing test** — `OriginTag` renders the detalle text and an amber marker for `fuente="sintetico"`; `formatAntiguedad` returns `"hace 2 h"` for a 2-hour-old ISO string.

- [ ] **Step 2: Run it, see it fail.**

- [ ] **Step 3: Implement** `origen.ts`, `OriginTag.tsx`, `DemoBanner.tsx`; mount `<DemoBanner/>` at the top of `AppShell`'s content area; render an `<OriginTag/>` beside each metric in `ZoneInsightPanel`.

- [ ] **Step 4: Run the test + `npm run build`** → green/clean.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/lib/origen.ts frontend/src/components/ui/OriginTag.tsx frontend/src/components/shell/DemoBanner.tsx frontend/src/components/shell/AppShell.tsx frontend/src/features/cropmap/ZoneInsightPanel.tsx frontend/src/components/ui/OriginTag.test.tsx
git commit -m "feat(ui): OriginTag chip + dismissible DemoBanner; label every metric's source

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>"
```

**— End of Phase B. Run the full backend suite (`cd backend && .venv/Scripts/python.exe -m pytest`) and `npm run build`; both green before starting Phase C. Update the `CLAUDE.MD` phase table with a Phase B row.**

---

## Task 9: backend `GET /api/mapa/capturas` + `GET /api/mapa/tiles`

**Files:**
- Modify: `backend/app/models/mapa.py`, `backend/app/services/mapa_service.py`, `backend/app/api/mapa.py`
- Test: `backend/tests/test_mapa_capturas_tiles.py`

**Interfaces:**
- Consumes: `gibs.tile_layers()` (Task 4), `app.core.clock`.
- Produces:
  - `CapturaSatelital(fecha: date, nubosidad_pct: float, fuente: str)`, `CapturasResponse(bbox: list[float], capturas: list[CapturaSatelital])`.
  - `TileLayer(id: str, nombre: str, url_template: str, attribution: str, tipo: str)`, `TilesResponse(layers: list[TileLayer])`.
  - `GET /api/mapa/capturas?bbox=min_lon,min_lat,max_lon,max_lat` → `CapturasResponse` (demo: one capture every ~5 days over the last 30, deterministic cloudiness).
  - `GET /api/mapa/tiles` → `TilesResponse` (from `gibs.tile_layers()` when `GIBS_ENABLED`, else `layers: []`).

- [ ] **Step 1: failing test** — `capturas` returns ≥5 dated entries spaced ~5 days, newest ≤ today; `tiles` returns the `NDVI` and `TRUE_COLOR` layers when `GIBS_ENABLED=True`.
- [ ] **Step 2: run, fail.**
- [ ] **Step 3: implement** the two models, `mapa_service.build_capturas` / `build_tiles`, the two routes.
- [ ] **Step 4: run, pass.**
- [ ] **Step 5: commit** `feat(mapa): capturas (Sentinel-2 acquisition dates) and tiles (GIBS layers) endpoints`.

---

## Task 10: `useMapTools` store + `MapToolbar` rail

**Files:**
- Create: `frontend/src/features/cropmap/useMapTools.ts`, `frontend/src/features/cropmap/MapToolbar.tsx`
- Modify: `frontend/src/features/cropmap/CropMapPage.tsx` (mount the rail)
- Test: `frontend/src/features/cropmap/useMapTools.test.ts`

**Interfaces:**
- Produces:
  - `type ToolId = "polygon"|"rectangle"|"coordinate"|"measure"|"layers"|"pin"|"export"|"scada"|null`
  - `useMapTools` (zustand): `{ activeTool: ToolId, setTool(t: ToolId): void, activeLayer: string, setLayer(id: string): void, pins: Pin[], addPin(p): void, removePin(id): void, measureUnits: "m"|"km", toggleUnits(): void, drawHistory: LatLng[][], undo(): void, redo(): void }`. `setTool` enforces one active draw tool at a time (setting a new draw tool clears any in-progress geometry).
  - `<MapToolbar />` — 9 `lucide` icon buttons in a fixed left column, tooltip on hover, `aria-pressed` on the active one.

- [ ] **Step 1: failing test** — `setTool("polygon")` then `setTool("rectangle")` leaves only `rectangle` active; `undo()` after two vertex pushes leaves one.
- [ ] **Step 2–4:** implement, run, pass.
- [ ] **Step 5: commit** `feat(cropmap): map-tools zustand store + toolbar rail`.

---

## Task 11: draw tools — polygon + rectangle → `/api/terrenos/ambiente`

**Files:**
- Create: `frontend/src/features/cropmap/tools/PolygonDrawTool.tsx`, `tools/RectangleDrawTool.tsx`
- Modify: `frontend/src/features/cropmap/CropMap.tsx` (mount tools inside `MapContainer`, expose `useMap()` to them)
- Test: Playwright step in `frontend/scripts/e2e.mjs` (or a new `e2e-cropmap.mjs`): activate polygon, click 4 points, double-click, assert the panel shows NDVI + an OriginTag.

**Interfaces:**
- Consumes: `useMapTools`, `react-leaflet` `useMap()` and `useMapEvents()`, `useComputeAmbiente` (existing hook calling `POST /api/terrenos/ambiente`).
- Produces: on close, both tools call `onGeometry(ring: [number, number][])` with GeoJSON `[lon, lat]` order; `CropMap` passes that to `useComputeAmbiente` and opens `ZoneInsightPanel`.

- [ ] **Step 1: failing e2e** — the polygon flow leaves the panel empty today.
- [ ] **Step 2–4:** hand-rolled Leaflet handlers (no `leaflet-draw`): `PolygonDrawTool` collects `map.on('click')` vertices + a rubber-band polyline, `dblclick` closes; `RectangleDrawTool` uses `mousedown`/`mousemove`/`mouseup` with `L.rectangle`. Convert to `[lon,lat]` ring, call the hook.
- [ ] **Step 5: commit** `feat(cropmap): polygon and rectangle draw tools feed the insight panel`.

---

## Task 12: coordinate search · measure · layer switcher · pins · export · SCADA overlay

**Files:**
- Create: `frontend/src/features/cropmap/tools/CoordinateSearch.tsx`, `MeasureTool.tsx`, `LayerSwitcher.tsx`, `InspectionPins.tsx`, `ExportTool.tsx`, `ScadaZonesOverlay.tsx`
- Create: `frontend/src/hooks/useTiles.ts`
- Modify: `CropMap.tsx` (mount them, gated by `activeTool` / `activeLayer`)
- Test: `useMapTools.test.ts` extensions (pin add/remove, unit toggle) + a Playwright pass for coordinate-search recentre.

**Interfaces:**
- `CoordinateSearch`: parses `"19.45, -70.70"` or two fields; `map.setView([lat,lon], 16)`; drops a pin via `addPin`.
- `MeasureTool`: click to add points; shows running distance (haversine) + area (`@turf/area` on ≥3 points); clears on deactivate.
- `LayerSwitcher`: radio over `useTiles()` layers (`NDVI`/`NDWI`/`TRUE_COLOR`/`térmico`); swaps the Leaflet `TileLayer` `url`.
- `InspectionPins`: renders `pins` as `L.marker`s with a note `<Popup>`; side list with remove.
- `ExportTool`: always offers `selection.geojson` (Blob download); PNG only when a `.leaflet-container canvas` exists (tile canvas) — otherwise a tooltip "PNG no disponible con esta capa".
- `ScadaZonesOverlay`: `useScada()` zones as `L.polygon`s coloured by `estado`, toggle from the store.

- [ ] **Step 1–4:** per tool, smallest test that fits (store logic gets a unit test; visual tools get a Playwright smoke).
- [ ] **Step 5: commit** `feat(cropmap): coordinate search, measure, layers, pins, export, SCADA overlay`.

---

## Task 13: `ZoneInsightPanel` extension + `SatelliteSourceBar`

**Files:**
- Modify: `frontend/src/features/cropmap/ZoneInsightPanel.tsx`
- Create: `frontend/src/features/cropmap/SatelliteSourceBar.tsx`
- Modify: `frontend/src/features/cropmap/CropMapPage.tsx` (mount the bar at the bottom of the map pane)
- Test: Playwright — the bar shows "Estimación sintética — sin proveedor satelital conectado" in demo, and every metric row has an `OriginTag`.

**Interfaces:**
- Consumes: `AmbienteTerreno` (now with `origen`), `ClimaResumen` fields surfaced via the ambiente response (add `ndwi`, `et0_mm`, `lluvia_mm_next_6h` to `AmbienteTerreno` in a tiny model bump if not already there — **note:** this touches Task 6's model; if Task 6 is already merged, this is an additive field + a service line).
- Produces: `<SatelliteSourceBar origen={MetaOrigen} clima={MetaOrigen} />` — one fixed strip, text built from the two `MetaOrigen`s via `formatAntiguedad`.

- [ ] **Step 1–4:** add the rows + the bar; wire text from `origen`.
- [ ] **Step 5: commit** `feat(cropmap): NDWI/ET0/rain rows with per-value origin + fixed satellite source bar`.

---

## Task 14: Artifact mockup checkpoint + wire-up + Phase C close

**Files:**
- Create: `docs/superpowers/mockups/2026-09-09-satellite-view.html` (static mockup: rail + map placeholder + panel + source bar, using the real design tokens)
- Modify: `CropMapPage.tsx` final layout
- Test: `cd frontend && npm run build`; full Playwright e2e; `cd backend && .venv/Scripts/python.exe -m pytest`

- [ ] **Step 1: Build the static mockup** and publish it as an Artifact for Jhail. **STOP and wait for his feedback** before the polish pass.
- [ ] **Step 2:** apply his notes to the real components.
- [ ] **Step 3:** final `CropMapPage` layout — rail left, map centre, panel right (drawer under 1280 px), `SatelliteSourceBar` pinned bottom.
- [ ] **Step 4:** run `npm run build` (clean), full Playwright e2e (green), full backend suite (green).
- [ ] **Step 5: commit** `feat(cropmap): satellite toolbar wired end-to-end` + update `CLAUDE.MD` Phase C row.

---

## Self-Review

**1. Spec coverage (secciones 5 y 6):**
- 5.1 `MetaOrigen` (fuente/detalle/capturado_en/confianza) → Task 1. ✔
- 5.1 "cada respuesta con valores medidos gana `origen`" → Tasks 6, 13 (terreno/zonas-verdes/ambiente). ✔ *(KPIs and forecast responses are Phase D's surface — out of B/C scope; noted.)*
- 5.2 `OriginTag`, `DemoBanner`, chip por tarjeta → Task 8. ✔
- 5.3 `open_meteo.py` (nuevo Protocol `ClimateDataProvider`) → Tasks 2, 3. `copernicus.py` real → Task 4. `gibs.py` URL builder → Task 4. `factory` real-vs-demo → Task 5. Config slots → Task 5. ✔
- 5.4 `seed_demo` no-op fuera de `DEMO_MODE` salvo `SEED_DEMO_TO_SUPABASE` → Task 5. ✔
- 5.5 tests: `MetaOrigen`, `OpenMeteoProvider` con httpx mockeado, factory real-vs-demo, seed gating → Tasks 1,3,5. ✔
- 6.1 las 9 herramientas (lápiz, rectángulo, buscar coords, medir, comparador temporal, capas, pin, exportar, zonas SCADA) → Tasks 10 (rail), 11 (dibujo), 12 (resto). *Comparador temporal (herramienta 5) usa `GET /api/mapa/capturas` (Task 9); su UI (`TimeCompareSlider`) entra en Task 12 como parte de "layers/compare" — **añadir explícitamente** al implementar Task 12.* ✔ con nota
- 6.2 lectura de la geometría + franja inferior `SatelliteSourceBar` → Tasks 11, 13. ✔
- 6.3 endpoints: `/api/terrenos/ambiente` con provider real → Task 6; `zonas-verdes` con `origen` → Task 6; `/api/mapa/capturas` nuevo → Task 9; `/api/mapa/tiles` nuevo → Task 9. ✔
- 6.4 archivos frontend nuevos → Tasks 10–13. `html2canvas` — **evitado**: Task 12 hace el PNG sólo si hay canvas de tiles, sin dependencia nueva; GeoJSON siempre. `leaflet-draw` — evitado, handlers propios (Task 11). ✔

**2. Placeholder scan:** Tasks 1–3, 8–9 llevan código real. Tasks 4, 6, 7, 10–14 describen módulos grandes (Copernicus OAuth, componentes Leaflet) por interfaz + puntos clave + pasos concretos, no por "TODO"; el detalle fino de cada componente Leaflet se cierra contra el mockup (Task 14) — que es un checkpoint explícito, no un placeholder. `TimeCompareSlider` marcado como "añadir en Task 12".

**3. Type consistency:**
- `MetaOrigen` — misma forma en Task 1 (def), 6 (uso backend), 8/13 (uso frontend `origen.ts`). ✔
- `ClimaResumen` / `ClimaHorario` — def Task 2, parseo Task 3, uso Task 6/13. ✔
- `get_climate_data_provider()` — def Task 5, uso Task 6. `get_remote_data_provider()` firma intacta. ✔
- `ProviderNotConfigured` — def Task 4 (`errors.py`), captura Task 5. ✔
- `ToolId` union — def Task 10, consumido Tasks 11–12; incluye los 8 modos + `null` (capas y comparador comparten `"layers"`). ✔
- `onGeometry(ring: [number,number][])` en orden `[lon,lat]` — Task 11 produce, `useComputeAmbiente` (POST `/api/terrenos/ambiente`, body `poligono: list[list[float]]`) consume; coincide con `AmbienteRequest`. ✔

Issues encontrados y corregidos inline: (a) el spec dice `/api/mapa/ambiente`; el plan usa `/api/terrenos/ambiente` (real) en todas las tareas. (b) `html2canvas` del spec 6.4 se elimina como dependencia; Task 12 documenta el fallback. (c) `TimeCompareSlider` explicitado en Task 12.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-09-09-phase-bc-data-truth-and-satellite-toolbar.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — a fresh subagent per task, review between tasks.

**2. Inline Execution** — tasks run in this session via executing-plans, checkpoints at end of Phase B (after Task 8) and at the mockup (Task 14 Step 1).

**Which approach?**
