"""
Purpose: STUB. Real OperationalDataProvider: a generic HTTP client to the
         partner's irrigation system. Not implemented - we do not have access to
         that system yet and its API contract is unconfirmed. Documented so the
         integration phase is wiring, not redesign.
Inputs:  zona ids, a datetime window, Recomendacion objects.
Outputs: list[EventoOperativo]; EventoOperativo | None; acknowledgement dict.

TODO(operational-provider): implement the HTTP client.
  Config : OPERATIONAL_API_BASE_URL and OPERATIONAL_API_TOKEN from Settings.
           Use httpx with explicit timeouts and a small retry/backoff.
  Endpoints (to confirm with the partner):
    GET  {base}/zones/{zona_id}/events?from=&to=   -> [ ... ] -> EventoOperativo
    GET  {base}/zones/{zona_id}/irrigations/last   -> { ... } -> EventoOperativo | None
    POST {base}/recommendations   body = Recomendacion (JSON)
         -> 2xx + { ack_id, received_at }
  HARD RULE: send_recommendation only delivers a signal. Bloom Watch must never
             call an "execute", "start-irrigation" or actuation endpoint. If the
             partner API exposes only actuation and no signal inbox, stop and
             renegotiate the integration contract - do not work around it.
  Map    : translate the partner's enums to our domain Literals
           (tipo: "riego" / "fertilizacion" / "tratamiento";
            origen: "sistema_externo" / "manual"). Reject unmapped values loudly.
"""
from __future__ import annotations

from datetime import datetime

from app.models import EventoOperativo, Recomendacion

_STUB_MESSAGE = (
    "HttpOperationalProvider is a stub. Set DEMO_MODE=true to use "
    "MockOperationalProvider, or implement TODO(operational-provider) in "
    "app/providers/http_operational.py."
)


class HttpOperationalProvider:
    """Not implemented. See the module docstring TODO."""

    def __init__(self, *, base_url: str | None = None, token: str | None = None) -> None:
        self._base_url = base_url
        self._token = token

    def get_events(
        self, zona_ids: list[str], desde: datetime, hasta: datetime
    ) -> list[EventoOperativo]:
        raise NotImplementedError(_STUB_MESSAGE)

    def get_last_irrigation(self, zona_id: str) -> EventoOperativo | None:
        raise NotImplementedError(_STUB_MESSAGE)

    def send_recommendation(self, rec: Recomendacion) -> dict:
        raise NotImplementedError(_STUB_MESSAGE)
