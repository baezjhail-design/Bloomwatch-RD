"""
Purpose: Deterministic phenology for the Prediction & Irrigation screen. Growing
         Degree Days (GDD) accumulated from daily mean temperature since the
         zone's transplant date, then each future crop stage (trasplante ->
         floracion -> maduracion -> cosecha) projected by dividing the remaining
         GDD by the recent daily accrual rate. Pure agronomy, no ML.
Inputs:  a zone's recent LecturaRemota, the crop's FenologiaCultivo block, and
         the transplant day index.
Outputs: accumulated GDD, recent daily rate, and a list of projected stages with
         a day range that widens with distance.
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from app.models import LecturaRemota
from app.services.crop_profiles import FenologiaCultivo

# Readings used to estimate the recent daily GDD accrual rate.
_VENTANA_TASA = 10
_EPS_TASA = 0.5  # floor on GDD/day so a cold spell never divides by ~0


def gdd_diario(temp_media_c: float, base_c: float) -> float:
    """GDD contributed by one day. Never negative."""
    return max(0.0, temp_media_c - base_c)


def acumular_gdd(
    lecturas_diarias: list[LecturaRemota], base_c: float, desde: datetime
) -> float:
    """Sum of daily GDD from `desde` to the last reading. The demo feed carries
    one reading per day, so each reading stands in for that day's mean temp."""
    total = 0.0
    for lectura in lecturas_diarias:
        if lectura.timestamp < desde:
            continue
        total += gdd_diario(lectura.temperatura_c, base_c)
    return round(total, 1)


def tasa_gdd_reciente(
    lecturas_diarias: list[LecturaRemota], base_c: float
) -> tuple[float, float]:
    """(mean, stdev) of the last `_VENTANA_TASA` daily GDD values. Used both to
    project stage dates and to widen their range."""
    ordenadas = sorted(lecturas_diarias, key=lambda r: r.timestamp)
    valores = [gdd_diario(r.temperatura_c, base_c) for r in ordenadas[-_VENTANA_TASA:]]
    if not valores:
        return _EPS_TASA, 0.0
    media = sum(valores) / len(valores)
    if len(valores) < 2:
        return max(media, _EPS_TASA), 0.0
    var = sum((v - media) ** 2 for v in valores) / (len(valores) - 1)
    return max(media, _EPS_TASA), math.sqrt(var)


def proyectar_etapas(
    gdd_acumulado: float,
    tasa_gdd_dia: float,
    sigma_gdd_dia: float,
    fenologia: FenologiaCultivo,
    dia_actual: int,
    fecha_actual: date,
) -> list[dict]:
    """One projected stage per `fenologia.etapas` entry. For a stage already
    reached, `alcanzado` is True and the day is estimated backwards; for a future
    stage the day is `dia_actual + remaining_gdd / rate`, with a +/- range from
    the recent GDD variance that grows with the square root of the distance."""
    tasa = max(tasa_gdd_dia, _EPS_TASA)
    hitos: list[dict] = []
    for etapa in fenologia.etapas:
        faltante = etapa.gdd_objetivo - gdd_acumulado
        if faltante <= 0.0:
            # Already there. Estimate how many days ago it was crossed.
            dias_atras = math.ceil(-faltante / tasa)
            dia_est = max(0, dia_actual - dias_atras)
            hitos.append(
                {
                    "nombre": etapa.nombre,
                    "dia_estimado": dia_est,
                    "dia_min": dia_est,
                    "dia_max": dia_actual,
                    "fecha_estimada": fecha_actual - timedelta(days=dia_actual - dia_est),
                    "alcanzado": True,
                }
            )
            continue
        dias_faltantes = faltante / tasa
        dia_est = dia_actual + math.ceil(dias_faltantes)
        margen = math.ceil(
            1.96 * sigma_gdd_dia * math.sqrt(max(dias_faltantes, 1.0)) / tasa
        )
        hitos.append(
            {
                "nombre": etapa.nombre,
                "dia_estimado": dia_est,
                "dia_min": max(dia_actual, dia_est - margen),
                "dia_max": dia_est + margen,
                "fecha_estimada": fecha_actual + timedelta(days=dia_est - dia_actual),
                "alcanzado": False,
            }
        )
    return hitos
