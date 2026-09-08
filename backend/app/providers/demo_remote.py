"""
Purpose: Demo implementation of RemoteDataProvider. Produces synthetic but
         plausible NDVI / soil-moisture / temperature series with daily
         seasonality, noise, a per-zone trend, and soil moisture inversely
         correlated with days since the last irrigation. Fully reproducible: the
         fixed seed lives in app.providers._demo_world.
Inputs:  zona ids and a datetime window.
Outputs: list[LecturaRemota] with fuente="demo".
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.models import LecturaRemota
from app.providers import _demo_world as world


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class DemoRemoteProvider:
    """Deterministic synthetic remote-sensing feed for demos and tests."""

    def get_readings(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[LecturaRemota]:
        if desde > hasta:
            return []
        first_day = world.day_index(desde)
        last_day = world.day_index(hasta)
        readings: list[LecturaRemota] = []
        for zona_id in zona_ids:
            for day_idx in range(first_day, last_day + 1):
                ts = world.timestamp_for_day(day_idx)
                if ts < desde or ts > hasta:
                    continue
                readings.append(self._reading(zona_id, day_idx, ts))
        readings.sort(key=lambda r: (r.zona_id, r.timestamp))
        return readings

    def get_latest(self, zona_ids: list[str]) -> list[LecturaRemota]:
        today = world.day_index(datetime.now(timezone.utc))
        return [
            self._reading(zona_id, today, world.timestamp_for_day(today))
            for zona_id in zona_ids
        ]

    def _reading(self, zona_id: str, day_idx: int, ts: datetime) -> LecturaRemota:
        dry_days = world.days_since_irrigation(zona_id, day_idx)
        season = world.seasonal(day_idx)
        stress = world.zone_stress_level(zona_id)   # 0 for most zones

        humedad = (
            46.0
            - 3.0 * dry_days                       # inverse correlation with dryness
            + 2.0 * season
            - 13.0 * stress                        # chronic-problem zones run drier
            + world.noise(zona_id, day_idx, "humedad", 2.0)
        )

        ndvi = (
            world.zone_ndvi_baseline(zona_id)
            + world.zone_ndvi_trend_per_day(zona_id) * day_idx   # per-zone trend
            + 0.03 * season
            - 0.015 * max(0, dry_days - 3)          # mild water-stress penalty
            - 0.17 * stress                         # chronic-problem zones look worse
            + world.noise(zona_id, day_idx, "ndvi", 0.015)
        )

        temperatura = (
            27.0
            + 3.0 * season
            + 2.5 * world.diurnal(ts.hour)
            + world.noise(zona_id, day_idx, "temp", 1.0)
        )

        return LecturaRemota(
            id=f"demo-remote-{zona_id}-{day_idx:04d}",
            zona_id=zona_id,
            timestamp=ts,
            ndvi=round(_clamp(ndvi, 0.05, 0.92), 3),
            humedad_suelo_pct=round(_clamp(humedad, 8.0, 60.0), 1),
            temperatura_c=round(_clamp(temperatura, 14.0, 40.0), 1),
            fuente="demo",
        )
