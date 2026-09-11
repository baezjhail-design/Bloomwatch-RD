"""
Purpose: Provider interfaces. Bloom Watch fuses two independent data sources and
         must not be coupled to any concrete vendor: the satellite provider is
         not chosen yet, and the external irrigation system belongs to a partner
         we do not have access to. Every service depends only on these Protocols.
Inputs:  domain models from app.models.
Outputs: RemoteDataProvider and OperationalDataProvider structural interfaces.
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from app.models import EventoOperativo, LecturaRemota, Recomendacion
from app.models.clima import ClimaResumen, PrecipitacionDia


@runtime_checkable
class RemoteDataProvider(Protocol):
    """Feed (a): crop-state observations. Read-only from Bloom Watch's side."""

    def get_readings(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[LecturaRemota]:
        """All readings for the given zones within [desde, hasta]."""
        ...

    def get_latest(self, zona_ids: list[str]) -> list[LecturaRemota]:
        """The most recent reading available for each given zone."""
        ...


@runtime_checkable
class OperationalDataProvider(Protocol):
    """
    Feed (b): what the external irrigation system already did, plus the outbound
    channel for recommendations.
    """

    def get_events(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[EventoOperativo]:
        """All operational events for the given zones within [desde, hasta]."""
        ...

    def get_last_irrigation(self, zona_id: str) -> EventoOperativo | None:
        """The most recent irrigation event for one zone, or None."""
        ...

    def send_recommendation(self, rec: Recomendacion) -> dict:
        """
        Hand a recommendation to the external system and return its
        acknowledgement.

        This does NOT execute irrigation or any other field action. It only
        delivers the signal; a human professional decides whether to act on it.
        """
        ...


@runtime_checkable
class ClimateDataProvider(Protocol):
    """
    Hourly weather + reference ET0 for a point. This is the "real-time" half of
    the hybrid: the satellite gives crop state every few days, this gives
    temperature, humidity, rain and ET0 refreshed roughly hourly.
    """

    def get_clima(self, lat: float, lon: float) -> ClimaResumen:
        """Current hour, the next 24 h, and rain in the next 6 h for (lat, lon)."""
        ...

    def get_precipitacion_diaria(
        self, lat: float, lon: float, dias: int
    ) -> list[PrecipitacionDia]:
        """Expected rain per day for `dias` days starting today, for (lat, lon).
        Daily granularity, for horizons the hourly get_clima forecast does not
        reach (the Riesgos screen's water balance and irrigation simulator)."""
        ...
