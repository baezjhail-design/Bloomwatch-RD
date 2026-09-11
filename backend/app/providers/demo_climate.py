"""
Purpose: Deterministic stand-in for a real weather API. The same (lat, lon, hour)
         always yields the same 24 h series, so a frozen demo renders identically
         on every launch. Used by the provider factory whenever OPEN_METEO_ENABLED
         is off.
Inputs:  lat, lon; app.core.clock.now() for the base hour.
Outputs: ClimaResumen with origen.fuente = "sintetico".
"""
from __future__ import annotations

import math
import random
from datetime import timedelta

from app.core import clock
from app.models.clima import ClimaHorario, ClimaResumen, PrecipitacionDia
from app.models.origen import origen_sintetico


class DemoClimateProvider:
    """Deterministic ClimateDataProvider for demos and offline runs."""

    def get_clima(self, lat: float, lon: float) -> ClimaResumen:
        base = clock.now().replace(minute=0, second=0, microsecond=0)
        seed = hash((round(lat, 3), round(lon, 3), base.strftime("%Y%m%d%H")))
        rng = random.Random(seed)
        serie: list[ClimaHorario] = []
        for h in range(24):
            ts = base + timedelta(hours=h)
            # Diurnal curve: coldest before dawn, warmest mid-afternoon.
            diurnal = math.sin((ts.hour / 24) * 2 * math.pi - math.pi / 2)
            temp = 26.0 + 6.0 * diurnal + rng.uniform(-1.0, 1.0)
            hum = max(20.0, min(100.0, 70.0 - 25.0 * diurnal + rng.uniform(-5, 5)))
            soil = max(8.0, min(95.0, 40.0 + rng.uniform(-12.0, 12.0) - 6.0 * max(0.0, diurnal)))
            rain = round(max(0.0, rng.gauss(0.0, 0.6)), 2)
            et0 = round(
                max(0.0, 0.15 + 0.12 * max(0.0, diurnal) + rng.uniform(-0.02, 0.02)),
                3,
            )
            serie.append(
                ClimaHorario(
                    timestamp=ts,
                    temperatura_c=round(temp, 1),
                    humedad_rel_pct=round(hum, 1),
                    humedad_suelo_pct=round(soil, 1),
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

    def get_precipitacion_diaria(
        self, lat: float, lon: float, dias: int
    ) -> list[PrecipitacionDia]:
        hoy = clock.now().date()
        out: list[PrecipitacionDia] = []
        for i in range(dias):
            fecha = hoy + timedelta(days=i)
            seed = hash((round(lat, 3), round(lon, 3), fecha.isoformat()))
            rng = random.Random(seed)
            # Roughly 1 day in 4 carries rain; when it does, the amount is
            # log-normal-ish (many small showers, occasional heavy one), bounded
            # to a plausible daily total.
            llueve = rng.random() < 0.25
            if llueve:
                mm = round(min(25.0, max(0.0, rng.lognormvariate(1.1, 0.7))), 1)
                probabilidad = round(
                    min(1.0, max(0.0, 0.35 + mm / 30.0 + rng.uniform(-0.05, 0.05))), 2
                )
            else:
                mm = 0.0
                probabilidad = round(max(0.0, rng.uniform(0.0, 0.15)), 2)
            out.append(
                PrecipitacionDia(fecha=fecha, mm_esperados=mm, probabilidad=probabilidad)
            )
        return out
