"""
Purpose: Response / request shapes for the Automation screen — the catalogue of
         rules the analysis engine applies, and the per-crop thresholds that
         govern them (editable).
Inputs:  built by app.services.automatizacion_service.
Outputs: ReglaAutomatizacion, UmbralesCultivo, AutomatizacionConfig,
         UmbralesUpdate, ReglaToggle.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ReglaAutomatizacion(BaseModel):
    """One rule the engine applies. Read-only description plus an on/off flag."""

    id: str
    nombre: str
    descripcion: str
    tipo: Literal["alerta", "recomendacion"]
    severidad: Literal["atencion", "critico", "n/a"] = "n/a"
    # Name of the CropProfile field that governs this rule (or None for a fixed
    # rule such as the 48 h risk threshold).
    umbral_campo: str | None = None
    activa: bool = True


class UmbralesCultivo(BaseModel):
    """The editable thresholds for one crop, with a flag if they were changed."""

    cultivo: str
    humedad_optima_min_pct: float
    humedad_optima_max_pct: float
    tolerancia_humedad_pct: float
    umbral_termico_c: float
    rango_estres_termico_c: float
    ndvi_minimo: float
    ndvi_saludable: float
    dias_sin_riego_criticos: float
    modificado: bool = False


class AutomatizacionConfig(BaseModel):
    """Everything the Automation screen needs in one payload."""

    reglas: list[ReglaAutomatizacion]
    umbrales_por_cultivo: list[UmbralesCultivo]


class UmbralesUpdate(BaseModel):
    """A partial threshold edit for one crop. Any omitted field is unchanged."""

    humedad_optima_min_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    humedad_optima_max_pct: float | None = Field(default=None, ge=0.0, le=100.0)
    tolerancia_humedad_pct: float | None = Field(default=None, gt=0.0)
    umbral_termico_c: float | None = None
    rango_estres_termico_c: float | None = Field(default=None, gt=0.0)
    ndvi_minimo: float | None = Field(default=None, ge=-1.0, le=1.0)
    ndvi_saludable: float | None = Field(default=None, ge=-1.0, le=1.0)
    dias_sin_riego_criticos: float | None = Field(default=None, gt=0.0)


class ReglaToggle(BaseModel):
    activa: bool
