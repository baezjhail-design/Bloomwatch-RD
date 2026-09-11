"""
Purpose: Backs the Configuration screen. Assembles the predio + its zones, the
         ESP32 device fleet (devices that actually reported, over a deterministic
         demo fleet so the screen is never empty), and the per-feed data-provider
         options. Also validates a provider change.
Inputs:  Settings; a feed + provider id for a change.
Outputs: ConfiguracionSnapshot; ProviderOpcion on a change.

Provider selection is guarded: in DEMO_MODE only the demo/mock providers are
configured, so a live demo cannot switch to an unconfigured stub and break
inference. The real providers need credentials in the .env.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import Settings
from app.models.configuracion import (
    ConfiguracionSnapshot,
    DispositivoEstado,
    PredioConfig,
    ProviderOpcion,
    ZonaConfigRow,
)
from app.services import device_registry, scada_service

# Catalogue of providers per feed. `configurado` is decided per request from
# Settings; the demo/mock pair is always configured.
_PROVIDER_CATALOG: list[tuple[str, str, str]] = [
    ("remote", "demo", "Demo (datos sintéticos deterministas)"),
    ("remote", "nasa_power", "NASA POWER (clima)"),
    ("remote", "sentinel_hub", "Sentinel Hub (NDVI satelital)"),
    ("operational", "mock", "Mock (sistema de riego simulado)"),
    ("operational", "http_operational", "HTTP del sistema de riego real"),
]

_ACTIVE = {"remote": "demo", "operational": "mock"}


class ProviderNotConfigured(Exception):
    """The requested provider has no credentials configured."""


class ProviderUnknown(Exception):
    """No such feed/provider pair in the catalogue."""


def _battery_state(pct: float) -> str:
    if pct >= 40.0:
        return "ok"
    if pct >= 20.0:
        return "baja"
    return "critica"


def _signal_quality(rssi: int) -> str:
    if rssi >= -70:
        return "buena"
    if rssi >= -85:
        return "media"
    return "debil"


def device_status(state, origen: str, now: datetime) -> DispositivoEstado:
    minutes_since = (now - state.last_seen).total_seconds() / 60.0
    return DispositivoEstado(
        device_id=state.device_id,
        zona_codigo=state.zona_codigo,
        last_seen=state.last_seen,
        bateria_pct=state.bateria_pct,
        rssi=state.rssi,
        estado_bateria=_battery_state(state.bateria_pct),
        calidad_senal=_signal_quality(state.rssi),
        en_linea=minutes_since <= 30.0,
        origen=origen,
    )


def device_status_list(now: datetime) -> list[DispositivoEstado]:
    reported = {s.device_id: s for s in device_registry.list_states()}
    fleet = {s.device_id: s for s in device_registry.demo_fleet(now)}
    fleet.update(reported)  # a real report wins over the demo stand-in
    reported_ids = set(reported)
    return sorted(
        (
            device_status(s, "reportado" if s.device_id in reported_ids else "demo", now)
            for s in fleet.values()
        ),
        key=lambda d: (d.en_linea is False, d.zona_codigo),
    )


def _configurado(feed: str, provider_id: str, settings: Settings) -> bool:
    # In this phase the demo/mock pair is the only working implementation; the
    # real providers are stubs that need credentials and a finished client.
    if (feed, provider_id) in {("remote", "demo"), ("operational", "mock")}:
        return True
    if provider_id == "sentinel_hub":
        return bool(getattr(settings, "SENTINEL_HUB_CLIENT_ID", ""))
    if provider_id == "nasa_power":
        return bool(getattr(settings, "NASA_POWER_ENABLED", ""))
    if provider_id == "http_operational":
        return bool(getattr(settings, "OPERATIONAL_API_URL", ""))
    return False


def _providers(settings: Settings) -> list[ProviderOpcion]:
    return [
        ProviderOpcion(
            id=provider_id,
            nombre=nombre,
            feed=feed,
            configurado=_configurado(feed, provider_id, settings),
            activo=_ACTIVE[feed] == provider_id,
        )
        for feed, provider_id, nombre in _PROVIDER_CATALOG
    ]


def build_snapshot(settings: Settings) -> ConfiguracionSnapshot:
    # Device liveness ("is this node still reporting?") is a real-time property,
    # not an analysis input, so it uses the wall clock even when the demo clock
    # is frozen -- otherwise a live simulator node would read as offline.
    now = datetime.now(timezone.utc)
    predio = scada_service._load_predio("demo-predio")
    return ConfiguracionSnapshot(
        demo_mode=settings.DEMO_MODE,
        predio=PredioConfig(
            id=predio.id,
            nombre=predio.nombre,
            cultivo=predio.cultivo,
            superficie_ha=predio.superficie_ha,
            fecha_siembra=predio.fecha_siembra,
            lat=predio.ubicacion.lat,
            lon=predio.ubicacion.lon,
            zonas=[
                ZonaConfigRow(
                    codigo=z.codigo,
                    fila=z.fila,
                    columna=z.columna,
                    superficie_ha=z.superficie_ha,
                )
                for z in predio.zonas
            ],
        ),
        dispositivos=device_status_list(now),
        providers=_providers(settings),
    )


def set_provider(feed: str, provider_id: str, settings: Settings) -> ProviderOpcion:
    if (feed, provider_id) not in {(f, p) for f, p, _ in _PROVIDER_CATALOG}:
        raise ProviderUnknown(f"{feed}/{provider_id}")
    if not _configurado(feed, provider_id, settings):
        raise ProviderNotConfigured(provider_id)
    _ACTIVE[feed] = provider_id
    return next(p for p in _providers(settings) if p.feed == feed and p.id == provider_id)
