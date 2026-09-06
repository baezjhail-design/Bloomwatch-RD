"""
Purpose: Analysis-output domain models. `EstadoZona` is the health verdict the
         engine produces for a zone; `Alerta` is the operator-facing warning
         raised from it. These are suggestions and notifications, never commands.
Inputs:  Produced by the analysis engine (Phase 4) from feeds (a) and (b).
Outputs: Validated instances persisted (see app/db) and served to the dashboard.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EstadoZona(BaseModel):
    """Health verdict for one zone at one point in time."""

    zona_id: str
    timestamp: datetime
    estado: Literal["optimo", "atencion", "critico"]
    score_salud: float = Field(ge=0.0, le=100.0, description="0 = worst, 100 = best.")
    factores_riesgo: list[str] = Field(
        default_factory=list,
        description="Short human-readable reasons behind the verdict.",
    )


class Alerta(BaseModel):
    """A warning shown to the operator. `reconocida` flips when they acknowledge it."""

    id: str
    zona_id: str
    timestamp: datetime
    severidad: Literal["atencion", "critico"]
    mensaje: str = Field(min_length=1)
    reconocida: bool = False
