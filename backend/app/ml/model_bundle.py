"""
Purpose: The seam for loading trained models. A "bundle" is a joblib file in
         app/ml/artifacts/ holding a fitted estimator plus the metadata needed
         to call it safely (which features, in which order, trained when). The
         registry loads one bundle per kind -- 'risk', 'recomendacion',
         'alerta' -- and every consumer falls back to its built-in heuristic
         when no bundle is present, so the product never hard-fails.
Inputs:  *.joblib files in artifacts/ (see ml/MODEL_CONTRACT.md for the shape).
Outputs: get_model(kind) -> ModelBundle | None ; registry_status() for /api.

Nothing here executes anything in the field. Models only score.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

logger = logging.getLogger("bloomwatch.ml.registry")

ModelKind = Literal["risk", "recomendacion", "alerta"]

_ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"

# Filename (without .joblib) expected for each kind.
_ARTIFACT_NAMES: dict[str, str] = {
    "risk": "risk_critico_48h",
    "recomendacion": "recomendacion_riego",
    "alerta": "alerta_calidad_cultivo",
}


@dataclass
class ModelBundle:
    kind: str
    name: str
    version: str
    trained_at: str | None
    model: Any
    feature_names: tuple[str, ...]
    metadata: dict = field(default_factory=dict)

    @property
    def accuracy(self) -> float | None:
        acc = self.metadata.get("accuracy")
        return float(acc) if acc is not None else None


def _coerce_bundle(kind: str, raw: Any) -> ModelBundle | None:
    """Accept either a ModelBundle-shaped dict or a bare estimator+names dict."""
    if raw is None:
        return None
    if isinstance(raw, dict) and "model" in raw and "feature_names" in raw:
        return ModelBundle(
            kind=kind,
            name=raw.get("modelo") or raw.get("name") or _ARTIFACT_NAMES.get(kind, kind),
            version=str(raw.get("version", "1")),
            trained_at=raw.get("trained_at"),
            model=raw["model"],
            feature_names=tuple(raw["feature_names"]),
            metadata={
                k: v
                for k, v in raw.items()
                if k not in {"model", "feature_names", "modelo", "name", "version", "trained_at"}
            },
        )
    logger.warning("artefacto de '%s' con forma no reconocida; se ignora", kind)
    return None


@lru_cache
def get_model(kind: ModelKind) -> ModelBundle | None:
    """Load the bundle for `kind`, or None if there is no usable artifact."""
    path = _ARTIFACTS_DIR / f"{_ARTIFACT_NAMES[kind]}.joblib"
    if not path.is_file():
        return None
    try:
        import joblib

        return _coerce_bundle(kind, joblib.load(path))
    except Exception as exc:  # noqa: BLE001 - a bad artifact must not break the API
        logger.warning("no se pudo cargar el artefacto de '%s': %s", kind, exc)
        return None


def reload() -> None:
    """Drop the cache so a freshly dropped-in artifact is picked up."""
    get_model.cache_clear()


def registry_status() -> dict:
    out = {}
    for kind in _ARTIFACT_NAMES:
        bundle = get_model(kind)  # type: ignore[arg-type]
        out[kind] = {
            "loaded": bundle is not None,
            "source": bundle.name if bundle else "heuristica-fallback",
            "trained_at": bundle.trained_at if bundle else None,
        }
    return out
