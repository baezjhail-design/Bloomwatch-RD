"""
Purpose: Build Recomendacion objects from current state + forecast + 48 h risk,
         and hold the approval trail. THE product guarantee lives here: the
         external system is contacted ONLY from approve(), and only after a named
         professional approves. build_recommendation never contacts it.
Inputs:  a Zona, its EstadoZona, its recent readings/events, a CropProfile.
Outputs: Recomendacion objects; an approval result carrying the provider's ack.

State is process-local (in-memory); a durable store arrives with the database.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.core import clock
from app.ml import forecast, risk
from app.models import EstadoZona, EventoOperativo, LecturaRemota, Recomendacion
from app.models.geografia import Zona
from app.providers.base import OperationalDataProvider
from app.services.crop_profiles import CropProfile

_RECS: dict[str, Recomendacion] = {}
_counter = 0


class RecomendacionNotFound(Exception):
    """Raised when a recommendation id does not resolve."""


def _next_id() -> str:
    global _counter
    _counter += 1
    return f"rec-{_counter:06d}"


def _last_riego(eventos: list[EventoOperativo]) -> EventoOperativo | None:
    riegos = [e for e in eventos if e.tipo == "riego"]
    return max(riegos, key=lambda e: e.timestamp) if riegos else None


def _risk_features(
    latest: LecturaRemota | None,
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    estado: EstadoZona,
    profile: CropProfile,
    now: datetime,
) -> dict:
    riego = _last_riego(eventos)
    horas_riego = (
        (now - riego.timestamp).total_seconds() / 3600.0 if riego is not None else 720.0
    )
    ndvi = latest.ndvi if (latest and latest.ndvi is not None) else profile.ndvi_saludable
    return {
        "humedad_actual": latest.humedad_suelo_pct if latest else 0.0,
        "pendiente_humedad_h": forecast.slope_per_hour(
            sorted(lecturas, key=lambda r: r.timestamp)[-6:]
        ),
        "temperatura_c": latest.temperatura_c if latest else 30.0,
        "horas_desde_riego": horas_riego,
        "dosis_ultimo_riego": riego.dosis_l_m2 if riego is not None else 0.0,
        "ndvi": ndvi,
        "score_actual": estado.score_salud,
    }


def _confidence(hum_fc: dict, riesgo: dict) -> float:
    near = hum_fc.get("12h")
    near_conf = near.confianza if near and near.confianza else 0.3
    return float(min(0.95, max(0.05, 0.6 * near_conf + 0.4 * riesgo["confianza"])))


def _decide(
    zona: Zona,
    latest: LecturaRemota | None,
    eventos: list[EventoOperativo],
    hum_fc: dict,
    riesgo: dict,
    profile: CropProfile,
) -> tuple[str, dict, str]:
    lo = profile.humedad_optima_min_pct
    hi = profile.humedad_optima_max_pct
    objetivo = (lo + hi) / 2.0
    hum_now = latest.humedad_suelo_pct if latest else None
    h12 = hum_fc["12h"].valor
    cultivo = profile.cultivo

    proyecta_seco = h12 is not None and h12 < lo
    ya_seco = hum_now is not None and hum_now < lo
    riesgo_alto = riesgo["probabilidad"] >= 0.6

    if proyecta_seco or ya_seco or riesgo_alto:
        referencia = h12 if h12 is not None else (hum_now or lo)
        deficit = max(0.0, objetivo - referencia)
        dosis = round(min(4.0, max(0.8, 0.8 + deficit * 0.06)), 1)
        accion = f"Elevar riego a {dosis} L/m² en las próximas 6 horas"
        parametros = {"tipo": "riego", "dosis_l_m2": dosis, "ventana_horas": 6}
        justificacion = (
            f"La humedad de suelo ({(hum_now or 0):.0f}%) está por debajo del "
            f"óptimo del {cultivo} ({lo:.0f}-{hi:.0f}%) y el modelo proyecta "
            f"{(h12 or 0):.0f}% en 12 h; la probabilidad de que la zona entre en "
            f"estado crítico en 48 h es {riesgo['probabilidad'] * 100:.0f}%. Una "
            f"lámina de {dosis} L/m² la devuelve al rango sin saturar el perfil."
        )
        return accion, parametros, justificacion

    if h12 is not None and h12 > hi + profile.tolerancia_humedad_pct * 0.4:
        riego = _last_riego(eventos)
        base = riego.dosis_l_m2 if riego is not None else 2.0
        dosis = round(max(0.0, base * 0.5), 1)
        accion = "Reducir la próxima lámina de riego a la mitad"
        parametros = {"tipo": "riego", "dosis_l_m2": dosis, "ventana_horas": 12}
        justificacion = (
            f"El modelo proyecta {h12:.0f}% de humedad en 12 h, por encima del "
            f"óptimo del {cultivo} ({lo:.0f}-{hi:.0f}%). Bajar la lámina evita "
            f"anegamiento y pérdida de nutrientes por lixiviación."
        )
        return accion, parametros, justificacion

    if latest is not None and latest.temperatura_c > profile.umbral_termico_c + 1.0:
        accion = "Riego ligero y frecuente para mitigar estrés térmico (0.8 L/m² cada 4 h)"
        parametros = {
            "tipo": "riego",
            "dosis_l_m2": 0.8,
            "ventana_horas": 4,
            "modo": "enfriamiento",
        }
        justificacion = (
            f"Temperatura de {latest.temperatura_c:.0f}°C, sobre el umbral del "
            f"{cultivo} ({profile.umbral_termico_c:.0f}°C). Riegos cortos y "
            f"frecuentes bajan la temperatura del dosel por evaporación sin "
            f"encharcar."
        )
        return accion, parametros, justificacion

    accion = "Mantener la pauta de riego actual"
    parametros = {"tipo": "mantener"}
    justificacion = (
        f"La zona {zona.codigo} está dentro de parámetros y el pronóstico a 12 h "
        f"({(h12 or 0):.0f}% de humedad) se mantiene en el óptimo. Sin cambios "
        f"recomendados."
    )
    return accion, parametros, justificacion


def build_recommendation(
    zona: Zona,
    estado: EstadoZona,
    lecturas: list[LecturaRemota],
    eventos: list[EventoOperativo],
    profile: CropProfile,
    now: datetime | None = None,
) -> Recomendacion:
    """Compose a recommendation. Does NOT contact the external system."""
    now = now or clock.now()
    latest = max(lecturas, key=lambda r: r.timestamp) if lecturas else None

    hum_fc = forecast.forecast_humedad(lecturas, eventos, now)
    riesgo = risk.predict_risk_critico_48h(
        _risk_features(latest, lecturas, eventos, estado, profile, now)
    )
    accion, parametros, justificacion = _decide(
        zona, latest, eventos, hum_fc, riesgo, profile
    )

    rec = Recomendacion(
        id=_next_id(),
        zona_id=zona.id,
        timestamp=now,
        accion=accion,
        justificacion=justificacion,
        parametros=parametros,
        confianza=round(_confidence(hum_fc, riesgo), 2),
        requiere_confirmacion_humana=True,
    )
    _RECS[rec.id] = rec
    return rec


def get(rec_id: str) -> Recomendacion | None:
    return _RECS.get(rec_id)


def list_all() -> list[Recomendacion]:
    return sorted(_RECS.values(), key=lambda r: r.timestamp, reverse=True)


def list_history() -> list[Recomendacion]:
    """Recommendations a professional has already resolved (approved or discarded),
    newest decision first. Read-only; never contacts the external system."""
    resolved = [r for r in _RECS.values() if r.aprobada or r.descartada]
    return sorted(
        resolved,
        key=lambda r: r.aprobada_en or r.descartada_en or r.timestamp,
        reverse=True,
    )


def discard(rec_id: str) -> Recomendacion:
    """Close a recommendation without acting on it. Does NOT contact the external
    system — that path is approve() only."""
    rec = _RECS.get(rec_id)
    if rec is None:
        raise RecomendacionNotFound(rec_id)
    descartada = rec.model_copy(
        update={"descartada": True, "descartada_en": datetime.now(timezone.utc)}
    )
    _RECS[rec_id] = descartada
    return descartada


def approve(
    rec_id: str, aprobado_por: str, operational: OperationalDataProvider
) -> dict:
    """
    Register a professional's approval and ONLY THEN hand the recommendation to
    the external system. This is the single call site of
    OperationalDataProvider.send_recommendation in the whole product.
    """
    rec = _RECS.get(rec_id)
    if rec is None:
        raise RecomendacionNotFound(rec_id)
    if not aprobado_por or not aprobado_por.strip():
        raise ValueError("aprobado_por es obligatorio")

    aprobada = rec.model_copy(
        update={
            "aprobada": True,
            "aprobada_por": aprobado_por.strip(),
            "aprobada_en": datetime.now(timezone.utc),
        }
    )
    _RECS[rec_id] = aprobada
    acuse = operational.send_recommendation(aprobada)
    return {"recomendacion": aprobada, "acuse": acuse}


def clear() -> None:
    """Reset all recommendation state. Tests only."""
    global _counter
    _RECS.clear()
    _counter = 0
