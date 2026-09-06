"""
Purpose: Operational domain model — feed (b). What the EXTERNAL irrigation system
         (or a person) already did in a zone. Bloom Watch records these events to
         explain crop state; it never issues them.
Inputs:  The external irrigation system's activity feed, or manual entries.
Outputs: Validated `EventoOperativo` instances for the analysis engine (Phase 4).
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EventoOperativo(BaseModel):
    """A single action applied to one zone at one point in time."""

    id: str
    zona_id: str
    timestamp: datetime
    tipo: Literal["riego", "fertilizacion", "tratamiento"]
    dosis_l_m2: float = Field(ge=0.0, description="Applied dose in litres per m².")
    nutrientes: dict | None = Field(
        default=None,
        description="Nutrient breakdown for fertilizacion events, if reported.",
    )
    origen: Literal["sistema_externo", "manual"]
