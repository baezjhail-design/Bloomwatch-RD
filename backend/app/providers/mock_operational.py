"""
Purpose: Mock implementation of OperationalDataProvider. Simulates the external
         irrigation system's history (irrigation frequency and dose, occasional
         fertilization) from the shared deterministic world, and logs every
         recommendation it receives WITHOUT triggering any field action.
Inputs:  zona ids, a datetime window, Recomendacion objects.
Outputs: list[EventoOperativo]; EventoOperativo | None; and an acknowledgement
         dict from send_recommendation.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.models import EventoOperativo, Recomendacion
from app.providers import _demo_world as world

logger = logging.getLogger("bloomwatch.providers.mock_operational")

# Every Nth irrigation in a zone also carries fertilizer.
_FERTILIZE_EVERY = 4


class MockOperationalProvider:
    """Deterministic stand-in for the partner's irrigation system."""

    def __init__(self) -> None:
        # Recommendations handed to this provider. Inspected by tests and demos;
        # never acted upon.
        self.received_recommendations: list[Recomendacion] = []

    def get_events(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[EventoOperativo]:
        if desde > hasta:
            return []
        first_day = world.day_index(desde)
        last_day = world.day_index(hasta)
        events: list[EventoOperativo] = []
        for zona_id in zona_ids:
            schedule = [day for day in world.irrigation_schedule(zona_id) if day >= 0]
            for order, day_idx in enumerate(schedule):
                if day_idx < first_day or day_idx > last_day:
                    continue
                ts = world.timestamp_for_day(day_idx, hour=5)
                if ts < desde or ts > hasta:
                    continue
                events.append(self._event(zona_id, day_idx, ts, order))
        events.sort(key=lambda e: (e.zona_id, e.timestamp))
        return events

    def get_last_irrigation(self, zona_id: str) -> EventoOperativo | None:
        """Most recent watering event (tipo="riego"), skipping fertilizations."""
        today = world.day_index(datetime.now(timezone.utc))
        schedule = [day for day in world.irrigation_schedule(zona_id) if day >= 0]
        for order in range(len(schedule) - 1, -1, -1):
            day_idx = schedule[order]
            if day_idx > today:
                continue
            event = self._event(
                zona_id, day_idx, world.timestamp_for_day(day_idx, hour=5), order
            )
            if event.tipo == "riego":
                return event
        return None

    def send_recommendation(self, rec: Recomendacion) -> dict:
        """
        Deliver a recommendation to the (mock) external system.

        This method does not, and must not, start irrigation or any other field
        action. It records the signal and returns an acknowledgement only.
        """
        self.received_recommendations.append(rec)
        logger.info(
            "Recomendacion recibida (no ejecutada): id=%s zona=%s accion=%r confianza=%.2f",
            rec.id,
            rec.zona_id,
            rec.accion,
            rec.confianza,
        )
        return {
            "status": "received",
            "recomendacion_id": rec.id,
            "zona_id": rec.zona_id,
            "recibido_en": datetime.now(timezone.utc).isoformat(),
            "accion_ejecutada": False,
            "riego_disparado": False,
            "canal": "mock-operational",
            "detalle": (
                "Señal entregada al sistema externo. La ejecución la decide un "
                "profesional humano."
            ),
        }

    # -- internal ----------------------------------------------------------------

    def _event(
        self, zona_id: str, day_idx: int, ts: datetime, order: int
    ) -> EventoOperativo:
        if order > 0 and order % _FERTILIZE_EVERY == 0:
            return self._fertilization(zona_id, day_idx, ts)
        return self._irrigation(zona_id, day_idx, ts)

    def _irrigation(self, zona_id: str, day_idx: int, ts: datetime) -> EventoOperativo:
        dose = world.rng(f"{zona_id}|dose|{day_idx}").uniform(2.0, 3.5)
        return EventoOperativo(
            id=f"mock-op-{zona_id}-{day_idx:04d}",
            zona_id=zona_id,
            timestamp=ts,
            tipo="riego",
            dosis_l_m2=round(dose, 2),
            nutrientes=None,
            origen="sistema_externo",
        )

    def _fertilization(self, zona_id: str, day_idx: int, ts: datetime) -> EventoOperativo:
        generator = world.rng(f"{zona_id}|fert|{day_idx}")
        return EventoOperativo(
            id=f"mock-op-{zona_id}-{day_idx:04d}-fert",
            zona_id=zona_id,
            timestamp=ts,
            tipo="fertilizacion",
            dosis_l_m2=round(generator.uniform(1.0, 1.8), 2),
            nutrientes={
                "N": generator.choice([15, 18, 20]),
                "P": generator.choice([4, 5, 6]),
                "K": generator.choice([8, 10, 12]),
            },
            origen="sistema_externo",
        )
