"""
Purpose: Validate the Phase 8.1 model-loading seam:
         - build_features returns every key in FEATURE_SPEC and fuses the ESP32
           and remote streams;
         - the model registry returns None (heuristic fallback) for kinds with
           no artifact, and a usable bundle for the one that ships;
         - risk scoring still works through the seam.
Inputs:  crafted readings/events.
Outputs: pass/fail assertions.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.ml import features as feat
from app.ml import model_bundle, risk
from app.models import EstadoZona, EventoOperativo, LecturaRemota
from app.services.crop_profiles import get_profile

NOW = datetime(2026, 9, 15, 12, 0, tzinfo=timezone.utc)


def _remote(day, hum, ndvi=0.6):
    return LecturaRemota(
        id=f"r-{day}",
        zona_id="z-1",
        timestamp=NOW - timedelta(days=day),
        ndvi=ndvi,
        humedad_suelo_pct=hum,
        temperatura_c=29.0,
        fuente="demo",
    )


def _esp32(hours_ago, hum):
    return LecturaRemota(
        id=f"e-{hours_ago}",
        zona_id="z-1",
        timestamp=NOW - timedelta(hours=hours_ago),
        ndvi=None,
        humedad_suelo_pct=hum,
        temperatura_c=31.0,
        fuente="sensor",
    )


def _estado(score):
    return EstadoZona(
        zona_id="z-1", timestamp=NOW, estado="atencion", score_salud=score,
        factores_riesgo=[],
    )


def test_build_features_has_every_spec_key_and_fuses_streams():
    remotas = [_remote(6, 44.0), _remote(3, 40.0), _remote(0, 36.0)]
    esp32 = [_esp32(30, 33.0), _esp32(2, 28.0)]
    eventos = [
        EventoOperativo(
            id="ev1", zona_id="z-1", timestamp=NOW - timedelta(days=2),
            tipo="riego", dosis_l_m2=2.4, nutrientes=None, origen="sistema_externo",
        )
    ]
    vec = feat.build_features(
        lecturas_remotas=remotas, lecturas_esp32=esp32, eventos=eventos,
        estado=_estado(58.0), profile=get_profile("tabaco"), now=NOW,
    )
    assert set(vec) == set(feat.FEATURE_SPEC)
    assert vec["humedad_actual"] == 36.0          # newest remote
    assert vec["humedad_esp32"] == 28.0           # newest ESP32, not the remote
    assert vec["pendiente_humedad_h"] < 0         # drying trend
    assert vec["dosis_ultimo_riego"] == 2.4
    assert 0.0 < vec["dias_desde_esp32"] < 1.0
    assert vec["banda_humedad_min"] == get_profile("tabaco").humedad_optima_min_pct


def test_registry_fallbacks_and_shipping_artifact():
    # kinds with no artifact -> None (consumer uses its heuristic)
    assert model_bundle.get_model("recomendacion") is None
    assert model_bundle.get_model("alerta") is None
    # the shipping risk artifact loads into a usable bundle
    bundle = model_bundle.get_model("risk")
    assert bundle is not None
    assert bundle.feature_names
    status = model_bundle.registry_status()
    assert status["risk"]["loaded"] is True
    assert status["alerta"]["loaded"] is False


def test_risk_scoring_still_works_through_the_seam():
    fv = {name: 0.0 for name in risk.RISK_FEATURES}
    fv.update(humedad_actual=20.0, pendiente_humedad_h=-0.6, score_actual=40.0)
    out = risk.predict_risk_critico_48h(fv)
    assert 0.0 <= out["probabilidad"] <= 1.0
    assert out["horizonte_h"] == 48
    assert out["modelo"]
