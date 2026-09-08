"""
Purpose: Turn EstadoZona changes into Alerta records. Raise an alert when a zone
         enters (or worsens into) atencion/critico, with an anti-spam guard: the
         same alert for the same zone is not repeated within 30 minutes unless
         the state changed. Messages are concrete Spanish and name the datum that
         fired them. Alerts can be acknowledged.
Inputs:  EstadoZona from health_service plus the zone's grid code (for the message).
Outputs: Alerta records; list / acknowledge helpers for the API.

State is process-local (in-memory). A durable store arrives with the database
wiring in a later phase.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core import clock
from app.models import Alerta, EstadoZona

_REPEAT_WINDOW = timedelta(minutes=30)

# zona_id -> (estado, timestamp) of the last alert emitted for it.
_LAST_ALERT: dict[str, tuple[str, datetime]] = {}
# Every alert emitted this process, in insertion order.
_ALERTS: list[Alerta] = []
_counter = 0


def _severidad_for(estado: str) -> str | None:
    if estado in ("atencion", "critico"):
        return estado
    return None


def _title(estado: EstadoZona, zona_codigo: str) -> str:
    factor = estado.factores_riesgo[0] if estado.factores_riesgo else ""
    critico = estado.estado == "critico"
    if "humedad" in factor:
        return (
            f"Estrés hídrico severo en {zona_codigo}"
            if critico
            else f"Humedad por debajo del óptimo en {zona_codigo}"
        )
    if "temperatura" in factor:
        return (
            f"Estrés térmico severo en {zona_codigo}"
            if critico
            else f"Temperatura sobre el umbral en {zona_codigo}"
        )
    if "riego" in factor:
        return f"Sin riego prolongado en {zona_codigo}"
    if "NDVI" in factor:
        return f"Vigor vegetativo bajo en {zona_codigo}"
    if "Sin lecturas" in factor:
        return f"Zona {zona_codigo} sin datos de sensor"
    return f"Zona {zona_codigo} en {estado.estado}"


def register_from_estado(
    zona_codigo: str, estado: EstadoZona, now: datetime | None = None
) -> Alerta | None:
    """Emit an Alerta for this state if warranted and not anti-spammed."""
    now = now or clock.now()
    severidad = _severidad_for(estado.estado)

    if severidad is None:  # zone is fine again
        _LAST_ALERT.pop(estado.zona_id, None)
        return None

    last = _LAST_ALERT.get(estado.zona_id)
    if last is not None:
        last_estado, last_ts = last
        if last_estado == estado.estado and now - last_ts < _REPEAT_WINDOW:
            return None  # same state, too soon

    detalle = estado.factores_riesgo[0] if estado.factores_riesgo else "sin factor dominante"

    # Respect a rule the operator turned off on the Automation screen.
    from app.services import automatizacion_service

    rule_id = automatizacion_service.rule_id_for_factor(detalle)
    if rule_id is not None and not automatizacion_service.is_activa(rule_id):
        return None

    global _counter
    _counter += 1
    alerta = Alerta(
        id=f"alerta-{_counter:06d}",
        zona_id=estado.zona_id,
        timestamp=now,
        severidad=severidad,
        mensaje=f"{_title(estado, zona_codigo)} — {detalle}",
        reconocida=False,
    )
    _ALERTS.append(alerta)
    _LAST_ALERT[estado.zona_id] = (estado.estado, now)
    return alerta


def list_alertas(severidad: str | None = None, limit: int = 50) -> list[Alerta]:
    """Alerts newest first, optionally filtered by severity."""
    items = sorted(_ALERTS, key=lambda a: a.timestamp, reverse=True)
    if severidad is not None:
        items = [a for a in items if a.severidad == severidad]
    return items[: max(0, limit)]


def acknowledge(alerta_id: str) -> Alerta | None:
    """Mark one alert acknowledged. Returns it, or None if the id is unknown."""
    for alerta in _ALERTS:
        if alerta.id == alerta_id:
            alerta.reconocida = True
            return alerta
    return None


def clear() -> None:
    """Reset all alert state. Tests only."""
    global _counter
    _ALERTS.clear()
    _LAST_ALERT.clear()
    _counter = 0
