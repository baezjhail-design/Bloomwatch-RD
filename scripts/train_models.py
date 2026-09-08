#!/usr/bin/env python3
"""
Purpose: Train the 48 h risk classifier on synthetic historical data and
         serialize it to backend/app/ml/artifacts/ with joblib.
Inputs:  none (data is synthesized here). Run: python scripts/train_models.py
Outputs: backend/app/ml/artifacts/risk_critico_48h.joblib

The synthetic labels come from a crude 48 h projection: a sample is positive if
its projected soil moisture or projected score would fall into the critical band.
Label noise is added so the classifier does not learn a hard rule.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(_BACKEND))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.model_selection import cross_val_score  # noqa: E402

from app.ml.risk import RISK_FEATURES  # noqa: E402

_ARTIFACTS = _BACKEND / "app" / "ml" / "artifacts"


def _synthesize(n: int = 5000, seed: int = 20260906):
    rng = np.random.default_rng(seed)
    rows: list[list[float]] = []
    labels: list[int] = []
    for _ in range(n):
        humedad = float(rng.uniform(10.0, 60.0))
        pendiente = float(rng.normal(-0.15, 0.28))            # %/h
        temperatura = float(rng.uniform(22.0, 39.0))
        horas_riego = float(rng.uniform(2.0, 280.0))
        dosis = float(rng.choice([0.0, 1.5, 2.0, 2.5, 3.0, 3.5]))
        ndvi = float(rng.uniform(0.28, 0.86))
        score = float(np.clip(rng.normal(70.0, 18.0), 0.0, 100.0))

        proj_humedad = np.clip(humedad + pendiente * 48.0, 0.0, 100.0)
        thermal_pen = max(0.0, temperatura - 33.0) / 8.0
        proj_score = (
            score
            - max(0.0, 45.0 - proj_humedad) * 1.4
            - thermal_pen * 20.0
            - max(0.0, -pendiente) * 40.0
        )
        label = 1 if (proj_score < 45.0 or proj_humedad < 22.0) else 0
        if rng.random() < 0.05:
            label = 1 - label

        rows.append(
            [humedad, pendiente, temperatura, horas_riego, dosis, ndvi, score]
        )
        labels.append(label)
    return np.array(rows), np.array(labels)


def main() -> int:
    features, labels = _synthesize()
    model = LogisticRegression(max_iter=1000)
    cv_accuracy = float(np.mean(cross_val_score(model, features, labels, cv=5)))
    model.fit(features, labels)

    _ARTIFACTS.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": model,
        "feature_names": list(RISK_FEATURES),
        "modelo": "logreg-critico-48h",
        "accuracy": round(cv_accuracy, 3),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "n_samples": int(len(labels)),
        "positives": int(labels.sum()),
    }
    out = _ARTIFACTS / "risk_critico_48h.joblib"
    joblib.dump(bundle, out)
    print(
        f"trained risk model  cv_accuracy={cv_accuracy:.3f}  "
        f"positives={int(labels.sum())}/{len(labels)}  ->  {out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
