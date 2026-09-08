"""
Purpose: Backs the Automation screen. Exposes the fixed catalogue of rules the
         analysis engine applies (each naming the crop-profile threshold that
         governs it), lets an operator turn a rule on or off, and reads/writes
         the per-crop thresholds through crop_profiles (which the whole engine
         then reflects).
Inputs:  rule ids; crop names; partial threshold patches.
Outputs: ReglaAutomatizacion / UmbralesCultivo models; effective CropProfiles.

Rule on/off state is process-local (in-memory), like the other demo-phase
stores. alert_service consults is_activa() before raising an alert.
"""
from __future__ import annotations

from app.models.automatizacion import ReglaAutomatizacion, UmbralesCultivo
from app.services import crop_profiles

# The engine's rules, described from what health_service / alert_service /
# recommendation_service actually do. Order is display order.
_RULE_CATALOG: list[ReglaAutomatizacion] = [
    ReglaAutomatizacion(
        id="humedad_fuera_banda",
        nombre="Humedad fuera de la banda óptima",
        descripcion=(
            "Levanta una alerta cuando la humedad de suelo cae por debajo del "
            "mínimo óptimo del cultivo (o supera el máximo). La severidad sube a "
            "crítico cuanto más se aleja de la banda."
        ),
        tipo="alerta",
        severidad="atencion",
        umbral_campo="humedad_optima_min_pct",
    ),
    ReglaAutomatizacion(
        id="dias_sin_riego",
        nombre="Días sin riego",
        descripcion=(
            "Alerta cuando pasan más días sin riego que el máximo tolerado por "
            "el cultivo."
        ),
        tipo="alerta",
        severidad="atencion",
        umbral_campo="dias_sin_riego_criticos",
    ),
    ReglaAutomatizacion(
        id="estres_termico",
        nombre="Estrés térmico",
        descripcion=(
            "Alerta cuando la temperatura del aire supera el umbral térmico del "
            "cultivo."
        ),
        tipo="alerta",
        severidad="atencion",
        umbral_campo="umbral_termico_c",
    ),
    ReglaAutomatizacion(
        id="vigor_ndvi_bajo",
        nombre="Vigor vegetativo bajo (NDVI)",
        descripcion=(
            "Marca la zona como en riesgo cuando el NDVI cae por debajo del "
            "mínimo saludable del cultivo."
        ),
        tipo="alerta",
        severidad="atencion",
        umbral_campo="ndvi_minimo",
    ),
    ReglaAutomatizacion(
        id="riesgo_critico_riego",
        nombre="Recomendación de riego por riesgo a 48 h",
        descripcion=(
            "Genera una recomendación de riego cuando la probabilidad de que la "
            "zona entre en estado crítico en 48 h llega a 60 % (o la humedad ya "
            "está bajo la banda)."
        ),
        tipo="recomendacion",
        umbral_campo=None,
    ),
]

_RULES_BY_ID = {r.id: r for r in _RULE_CATALOG}
_disabled: set[str] = set()

# Maps a dominant risk-factor phrase (factores_riesgo[0]) to the rule that owns
# it, so alert_service can suppress a disabled rule's alerts.
_FACTOR_KEYWORDS: list[tuple[str, str]] = [
    ("humedad", "humedad_fuera_banda"),
    ("riego", "dias_sin_riego"),
    ("temperatura", "estres_termico"),
    ("NDVI", "vigor_ndvi_bajo"),
]


def list_reglas() -> list[ReglaAutomatizacion]:
    return [r.model_copy(update={"activa": r.id not in _disabled}) for r in _RULE_CATALOG]


def set_activa(rule_id: str, activa: bool) -> ReglaAutomatizacion:
    if rule_id not in _RULES_BY_ID:
        raise KeyError(rule_id)
    if activa:
        _disabled.discard(rule_id)
    else:
        _disabled.add(rule_id)
    return _RULES_BY_ID[rule_id].model_copy(update={"activa": rule_id not in _disabled})


def is_activa(rule_id: str) -> bool:
    return rule_id not in _disabled


def rule_id_for_factor(factor: str) -> str | None:
    for keyword, rule_id in _FACTOR_KEYWORDS:
        if keyword in factor:
            return rule_id
    return None


def _umbrales_model(cultivo: str) -> UmbralesCultivo:
    profile = crop_profiles.get_profile(cultivo)
    return UmbralesCultivo(
        cultivo=cultivo,
        humedad_optima_min_pct=profile.humedad_optima_min_pct,
        humedad_optima_max_pct=profile.humedad_optima_max_pct,
        tolerancia_humedad_pct=profile.tolerancia_humedad_pct,
        umbral_termico_c=profile.umbral_termico_c,
        rango_estres_termico_c=profile.rango_estres_termico_c,
        ndvi_minimo=profile.ndvi_minimo,
        ndvi_saludable=profile.ndvi_saludable,
        dias_sin_riego_criticos=profile.dias_sin_riego_criticos,
        modificado=crop_profiles.has_override(cultivo),
    )


def list_umbrales() -> list[UmbralesCultivo]:
    return [_umbrales_model(cultivo) for cultivo in crop_profiles.available_cultivos()]


def update_umbrales(cultivo: str, patch: dict) -> UmbralesCultivo:
    if cultivo.strip().lower() not in crop_profiles.available_cultivos():
        raise KeyError(cultivo)
    crop_profiles.apply_override(cultivo, patch)
    return _umbrales_model(cultivo)


def reset_umbrales(cultivo: str) -> UmbralesCultivo:
    if cultivo.strip().lower() not in crop_profiles.available_cultivos():
        raise KeyError(cultivo)
    crop_profiles.reset_override(cultivo)
    return _umbrales_model(cultivo)
