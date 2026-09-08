"""
Purpose: 48 h risk classifier - the probability a zone turns 'critico' within two
         days. The real model is a LogisticRegression trained by
         scripts/train_models.py and serialized to app/ml/artifacts/ with joblib.
         If the artifact is missing or unreadable, a transparent heuristic stands
         in so the API never hard-fails.
Inputs:  a feature dict with the keys in RISK_FEATURES.
Outputs: {horizonte_h, probabilidad, confianza, modelo}. This module only scores;
         it never triggers anything.
"""
from __future__ import annotations

import numpy as np

from app.ml.model_bundle import get_model

RISK_FEATURES = (
    "humedad_actual",
    "pendiente_humedad_h",
    "temperatura_c",
    "horas_desde_riego",
    "dosis_ultimo_riego",
    "ndvi",
    "score_actual",
)

class _HeuristicRisk:
    """Fallback used only when the trained artifact is unavailable."""

    modelo = "heuristica-fallback"
    confianza = 0.35

    @staticmethod
    def probabilidad(features: dict) -> float:
        score = features["score_actual"]
        drying = max(0.0, -features["pendiente_humedad_h"])
        low_moisture = max(0.0, 40.0 - features["humedad_actual"]) / 12.0
        z = (55.0 - score) / 12.0 + drying * 3.0 + low_moisture
        return float(1.0 / (1.0 + np.exp(-z)))


def predict_risk_critico_48h(features: dict) -> dict:
    """Score one feature dict through the trained 'risk' bundle when present,
    otherwise the transparent heuristic. The seam is app.ml.model_bundle."""
    bundle = get_model("risk")
    if bundle is None:
        return {
            "horizonte_h": 48,
            "probabilidad": round(_HeuristicRisk.probabilidad(features), 3),
            "confianza": _HeuristicRisk.confianza,
            "modelo": _HeuristicRisk.modelo,
        }

    x = np.array([[float(features[name]) for name in bundle.feature_names]])
    probabilidad = float(bundle.model.predict_proba(x)[0][1])
    return {
        "horizonte_h": 48,
        "probabilidad": round(probabilidad, 3),
        "confianza": round(bundle.accuracy if bundle.accuracy is not None else 0.7, 2),
        "modelo": bundle.name,
    }


def artifact_available() -> bool:
    return get_model("risk") is not None
