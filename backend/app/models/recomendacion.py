"""
Purpose: Recommendation domain model. This encodes the core product guarantee:
         Bloom Watch RECOMMENDS, it does not act. Every `Recomendacion` must be
         confirmed by a human professional before the external irrigation system
         does anything with it.
Inputs:  Produced by the recommendation engine (Phase 4).
Outputs: Validated instances served to the operator for confirmation.

Invariant: `requiere_confirmacion_humana` is always True. Constructing a
Recomendacion with it set to False raises a ValidationError by design.
"""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

LEYENDA_SUGERENCIA = (
    "Sugerencia generada por Bloom Watch. La decisión final y su ejecución "
    "corresponden al profesional a cargo."
)


class Recomendacion(BaseModel):
    """A suggested action for a zone, always pending human confirmation."""

    id: str
    zona_id: str
    timestamp: datetime
    accion: str = Field(min_length=1, description="What the engine suggests doing.")
    justificacion: str = Field(min_length=1, description="Why, in plain language.")
    parametros: dict = Field(
        default_factory=dict,
        description="Structured detail of the action (e.g. dose, window).",
    )
    confianza: float = Field(ge=0.0, le=1.0, description="Model confidence, 0..1.")
    requiere_confirmacion_humana: bool = True
    leyenda: str = Field(
        default=LEYENDA_SUGERENCIA,
        description="Disclaimer carried with every recommendation, in the data model.",
    )

    # Approval trail. A recommendation only reaches the external system after a
    # named professional approves it (see recommendation_service.approve).
    aprobada: bool = False
    aprobada_por: str | None = None
    aprobada_en: datetime | None = None

    # Dismissal trail. A discarded recommendation is closed without ever
    # contacting the external system (see recommendation_service.discard).
    descartada: bool = False
    descartada_en: datetime | None = None

    @field_validator("requiere_confirmacion_humana")
    @classmethod
    def _confirmation_is_mandatory(cls, value: bool) -> bool:
        """Reject any attempt to create a recommendation that self-authorizes."""
        if value is not True:
            raise ValueError(
                "requiere_confirmacion_humana must be True: Bloom Watch recommends, "
                "a human professional authorizes. Autonomous action is out of scope."
            )
        return True

    @field_validator("leyenda")
    @classmethod
    def _leyenda_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("leyenda must not be empty")
        return value
