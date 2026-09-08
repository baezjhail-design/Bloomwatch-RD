"""
Purpose: Remote-observation domain model — feed (a). Satellite or sensor indices
         that describe how the crop looks in a zone. Bloom Watch only reads this
         data in; it never writes it back to any external system.
Inputs:  Satellite/sensor providers or the DEMO data generator (see app/db).
Outputs: Validated `LecturaRemota` instances for the analysis engine (Phase 4).
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LecturaRemota(BaseModel):
    """A single crop-state reading for one zone at one point in time."""

    id: str
    zona_id: str
    timestamp: datetime
    ndvi: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
        description=(
            "Normalized Difference Vegetation Index. None for ground sensors "
            "that do not measure it."
        ),
    )
    humedad_suelo_pct: float = Field(ge=0.0, le=100.0)
    temperatura_c: float
    fuente: Literal["satelital", "sensor", "demo"]
