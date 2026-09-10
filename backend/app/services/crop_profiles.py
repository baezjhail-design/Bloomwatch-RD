"""
Purpose: Per-crop configuration for the analysis engine. Holds the ranges and
         thresholds a crop tolerates AND the weights the composite health score
         gives each factor. Kept as data, keyed by crop, so the scoring formula
         in health_service never hardcodes a weight.
Inputs:  a crop name.
Outputs: a CropProfile (falls back to a generic default for unknown crops).
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class EtapaFenologica(BaseModel):
    """One phenological stage and the accumulated GDD needed to reach it."""

    nombre: Literal["trasplante", "floracion", "maduracion", "cosecha"]
    gdd_objetivo: float = Field(ge=0.0)  # GDD acumulados para alcanzar la etapa


class FenologiaCultivo(BaseModel):
    """Deterministic GDD agronomy block for a crop. This is data, not a model:
    tunable exactly like the ranges and thresholds in the rest of this file.
    `etapas` is ordered with a strictly increasing `gdd_objetivo`."""

    base_c: float = Field(gt=0.0)  # temperatura base para el cálculo GDD
    etapas: list[EtapaFenologica]  # ordenadas, gdd_objetivo creciente

    @model_validator(mode="after")
    def _etapas_gdd_estrictamente_crecientes(self) -> "FenologiaCultivo":
        objetivos = [e.gdd_objetivo for e in self.etapas]
        if any(b <= a for a, b in zip(objetivos, objetivos[1:])):
            raise ValueError(
                "fenologia.etapas debe tener gdd_objetivo estrictamente creciente"
            )
        return self


def _etapas(
    trasplante: float, floracion: float, maduracion: float, cosecha: float
) -> list[EtapaFenologica]:
    return [
        EtapaFenologica(nombre="trasplante", gdd_objetivo=trasplante),
        EtapaFenologica(nombre="floracion", gdd_objetivo=floracion),
        EtapaFenologica(nombre="maduracion", gdd_objetivo=maduracion),
        EtapaFenologica(nombre="cosecha", gdd_objetivo=cosecha),
    ]


def _default_fenologia() -> FenologiaCultivo:
    """Generic phenology, shared by `_default` and any profile built without one."""
    return FenologiaCultivo(base_c=10.0, etapas=_etapas(0.0, 600.0, 1050.0, 1400.0))


class ScoreWeights(BaseModel):
    """Relative importance of each factor in score_salud. Must sum to ~1.0."""

    ndvi: float = Field(ge=0.0, le=1.0)
    humedad: float = Field(ge=0.0, le=1.0)
    estres_termico: float = Field(ge=0.0, le=1.0)
    dias_sin_riego: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _must_sum_to_one(self) -> "ScoreWeights":
        total = self.ndvi + self.humedad + self.estres_termico + self.dias_sin_riego
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"score weights must sum to 1.0, got {total:.4f}")
        return self


class CropProfile(BaseModel):
    """Everything the analysis engine needs to score one crop."""

    cultivo: str
    humedad_optima_min_pct: float = Field(ge=0.0, le=100.0)
    humedad_optima_max_pct: float = Field(ge=0.0, le=100.0)
    # How many percentage points outside the optimal band drive the humidity
    # sub-score to zero.
    tolerancia_humedad_pct: float = Field(gt=0.0)
    # Air temperature above which thermal stress starts accruing.
    umbral_termico_c: float
    # Degrees above the threshold that drive the thermal sub-score to zero.
    rango_estres_termico_c: float = Field(gt=0.0)
    ndvi_minimo: float = Field(ge=-1.0, le=1.0)
    ndvi_saludable: float = Field(ge=-1.0, le=1.0)
    # Days since the last irrigation that drive that sub-score to zero.
    dias_sin_riego_criticos: float = Field(gt=0.0)
    pesos: ScoreWeights
    # Deterministic GDD agronomy (data block, not part of the scoring engine).
    # Not editable from the Automation screen -> absent from EDITABLE_FIELDS.
    fenologia: FenologiaCultivo = Field(default_factory=_default_fenologia)

    @model_validator(mode="after")
    def _ranges_are_ordered(self) -> "CropProfile":
        if self.humedad_optima_min_pct >= self.humedad_optima_max_pct:
            raise ValueError("humedad_optima_min_pct must be < humedad_optima_max_pct")
        if self.ndvi_minimo >= self.ndvi_saludable:
            raise ValueError("ndvi_minimo must be < ndvi_saludable")
        objetivos = [e.gdd_objetivo for e in self.fenologia.etapas]
        if any(b <= a for a, b in zip(objetivos, objetivos[1:])):
            raise ValueError(
                "fenologia.etapas debe tener gdd_objetivo estrictamente creciente"
            )
        return self


_DEFAULT_KEY = "_default"

CROP_PROFILES: dict[str, CropProfile] = {
    # Cibao-valley tobacco (Villa González / Santiago) — the demo predio's crop,
    # listed first so the Automation screen opens on it. Prefers a moderate,
    # well-drained soil-moisture band; water stress during the growth phase scars
    # the leaf, and leaf temperature above the low thirties degrades quality.
    # NDVI runs a little lower than a tree crop at canopy close.
    "tabaco": CropProfile(
        cultivo="tabaco",
        humedad_optima_min_pct=38.0,
        humedad_optima_max_pct=58.0,
        tolerancia_humedad_pct=17.0,
        umbral_termico_c=32.0,
        rango_estres_termico_c=7.0,
        ndvi_minimo=0.44,
        ndvi_saludable=0.72,
        dias_sin_riego_criticos=5.0,
        pesos=ScoreWeights(
            ndvi=0.30, humedad=0.35, estres_termico=0.15, dias_sin_riego=0.20
        ),
        # Cibao cigar-tobacco extension figures. base 10 °C; flowering ~600 GDD,
        # ripe leaf ~1050 GDD, harvest ~1400 GDD from transplant. Tunable.
        fenologia=FenologiaCultivo(
            base_c=10.0, etapas=_etapas(0.0, 600.0, 1050.0, 1400.0)
        ),
    ),
    "banano": CropProfile(
        cultivo="banano",
        humedad_optima_min_pct=40.0,
        humedad_optima_max_pct=65.0,
        tolerancia_humedad_pct=20.0,
        umbral_termico_c=33.0,
        rango_estres_termico_c=8.0,
        ndvi_minimo=0.48,
        ndvi_saludable=0.72,
        dias_sin_riego_criticos=5.0,
        pesos=ScoreWeights(
            ndvi=0.30, humedad=0.35, estres_termico=0.15, dias_sin_riego=0.20
        ),
        # Analogous values for a long-cycle crop; base ~14 °C. Tunable.
        fenologia=FenologiaCultivo(
            base_c=14.0, etapas=_etapas(0.0, 900.0, 1600.0, 2200.0)
        ),
    ),
    "cafe": CropProfile(
        cultivo="cafe",
        humedad_optima_min_pct=35.0,
        humedad_optima_max_pct=55.0,
        tolerancia_humedad_pct=22.0,
        umbral_termico_c=30.0,
        rango_estres_termico_c=7.0,
        ndvi_minimo=0.50,
        ndvi_saludable=0.78,
        dias_sin_riego_criticos=7.0,
        pesos=ScoreWeights(
            ndvi=0.35, humedad=0.30, estres_termico=0.20, dias_sin_riego=0.15
        ),
        # Analogous perennial values; base ~10 °C. Tunable.
        fenologia=FenologiaCultivo(
            base_c=10.0, etapas=_etapas(0.0, 800.0, 1500.0, 2000.0)
        ),
    ),
    "aguacate": CropProfile(
        cultivo="aguacate",
        humedad_optima_min_pct=30.0,
        humedad_optima_max_pct=50.0,
        tolerancia_humedad_pct=18.0,
        umbral_termico_c=32.0,
        rango_estres_termico_c=8.0,
        ndvi_minimo=0.45,
        ndvi_saludable=0.70,
        dias_sin_riego_criticos=6.0,
        pesos=ScoreWeights(
            ndvi=0.30, humedad=0.30, estres_termico=0.20, dias_sin_riego=0.20
        ),
        # Long-cycle tree crop; base ~13 °C. Tunable.
        fenologia=FenologiaCultivo(
            base_c=13.0, etapas=_etapas(0.0, 950.0, 1700.0, 2400.0)
        ),
    ),
    "arroz": CropProfile(
        cultivo="arroz",
        humedad_optima_min_pct=70.0,
        humedad_optima_max_pct=95.0,
        tolerancia_humedad_pct=25.0,
        umbral_termico_c=35.0,
        rango_estres_termico_c=6.0,
        ndvi_minimo=0.50,
        ndvi_saludable=0.80,
        dias_sin_riego_criticos=3.0,
        pesos=ScoreWeights(
            ndvi=0.25, humedad=0.40, estres_termico=0.15, dias_sin_riego=0.20
        ),
        # Short-cycle paddy; base ~10 °C, quick to flowering. Tunable.
        fenologia=FenologiaCultivo(
            base_c=10.0, etapas=_etapas(0.0, 500.0, 900.0, 1200.0)
        ),
    ),
    _DEFAULT_KEY: CropProfile(
        cultivo="generico",
        humedad_optima_min_pct=35.0,
        humedad_optima_max_pct=60.0,
        tolerancia_humedad_pct=22.0,
        umbral_termico_c=33.0,
        rango_estres_termico_c=8.0,
        ndvi_minimo=0.45,
        ndvi_saludable=0.72,
        dias_sin_riego_criticos=6.0,
        pesos=ScoreWeights(
            ndvi=0.30, humedad=0.35, estres_termico=0.15, dias_sin_riego=0.20
        ),
    ),
}


# Runtime threshold overrides per crop, set from the Automation screen. Kept in
# memory (process-local); a durable store arrives with the database. Merged on
# top of the base profile by get_profile so the whole engine reacts.
_OVERRIDES: dict[str, dict] = {}

# Fields the Automation screen is allowed to edit. The score weights and the
# crop key are not editable here.
EDITABLE_FIELDS: tuple[str, ...] = (
    "humedad_optima_min_pct",
    "humedad_optima_max_pct",
    "tolerancia_humedad_pct",
    "umbral_termico_c",
    "rango_estres_termico_c",
    "ndvi_minimo",
    "ndvi_saludable",
    "dias_sin_riego_criticos",
)


def _base_profile(cultivo: str) -> CropProfile:
    return CROP_PROFILES.get(cultivo.strip().lower(), CROP_PROFILES[_DEFAULT_KEY])


def get_profile(cultivo: str) -> CropProfile:
    """The effective profile for `cultivo`: its base values with any runtime
    overrides merged on top (falls back to the generic default if unknown)."""
    base = _base_profile(cultivo)
    override = _OVERRIDES.get(cultivo.strip().lower())
    if not override:
        return base
    return base.model_copy(update=override)


def available_cultivos() -> list[str]:
    """The named crops (excludes the internal default)."""
    return [key for key in CROP_PROFILES if key != _DEFAULT_KEY]


def apply_override(cultivo: str, patch: dict) -> CropProfile:
    """Merge `patch` (a subset of EDITABLE_FIELDS) into the crop's overrides and
    return the new effective profile. Validates by constructing the profile."""
    key = cultivo.strip().lower()
    unknown = set(patch) - set(EDITABLE_FIELDS)
    if unknown:
        raise ValueError(f"campos no editables: {', '.join(sorted(unknown))}")
    merged = {**_OVERRIDES.get(key, {}), **patch}
    # Raises ValidationError if the result is inconsistent (e.g. min >= max).
    effective = _base_profile(cultivo).model_copy(update=merged)
    CropProfile.model_validate(effective.model_dump())
    _OVERRIDES[key] = merged
    return effective


def reset_override(cultivo: str) -> CropProfile:
    """Drop any runtime overrides for `cultivo`."""
    _OVERRIDES.pop(cultivo.strip().lower(), None)
    return get_profile(cultivo)


def has_override(cultivo: str) -> bool:
    return bool(_OVERRIDES.get(cultivo.strip().lower()))
