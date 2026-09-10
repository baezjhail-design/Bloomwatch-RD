"""
Purpose: Public surface of the domain model layer. Import domain types from here
         (`from app.models import Zona, Recomendacion`) so callers do not depend
         on the internal file split.
Inputs:  none.
Outputs: The Pydantic domain models. Layers exchange these models, never loose dicts.
"""
from app.models.estado import Alerta, EstadoZona
from app.models.geografia import Coordenada, Predio, Zona
from app.models.historial import (
    DistribucionEstados,
    EventoOperativoRow,
    HistorialPredio,
    RiegoDia,
    SeriePunto,
)
from app.models.operativo import EventoOperativo
from app.models.origen import MetaOrigen
from app.models.prediccion import (
    ConfianzaZonaRow,
    FenologiaZona,
    HitoFenologico,
    HitoProyeccion,
    IntervaloPrediccion,
    PrecisionHistorica,
    PrediccionPredio,
    PrediccionZona,
    ProyeccionZona,
    PuntoPrecision,
    PuntoProyeccion,
    RankingRiesgoRow,
    RiegoProgramadoDia,
    RiegoProgramadoEvento,
    RiesgoCritico,
)
from app.models.recomendacion import LEYENDA_SUGERENCIA, Recomendacion
from app.models.remoto import LecturaRemota
from app.models.scada import (
    PredioKpis,
    ScadaGrid,
    ScadaZona,
    ZonaDetalle,
    ZonaResumen,
)
from app.models.telemetry import (
    DeviceConfig,
    LocalThresholds,
    TelemetryAck,
    TelemetryIn,
)

__all__ = [
    "Coordenada",
    "Zona",
    "Predio",
    "LecturaRemota",
    "EventoOperativo",
    "MetaOrigen",
    "EstadoZona",
    "Alerta",
    "Recomendacion",
    "LEYENDA_SUGERENCIA",
    "IntervaloPrediccion",
    "RiesgoCritico",
    "PrediccionZona",
    "RankingRiesgoRow",
    "RiegoProgramadoEvento",
    "RiegoProgramadoDia",
    "PrediccionPredio",
    "PuntoProyeccion",
    "HitoProyeccion",
    "ProyeccionZona",
    "ConfianzaZonaRow",
    "HitoFenologico",
    "FenologiaZona",
    "PuntoPrecision",
    "PrecisionHistorica",
    "TelemetryIn",
    "TelemetryAck",
    "DeviceConfig",
    "LocalThresholds",
    "ScadaGrid",
    "ScadaZona",
    "ZonaResumen",
    "ZonaDetalle",
    "PredioKpis",
    "SeriePunto",
    "RiegoDia",
    "DistribucionEstados",
    "EventoOperativoRow",
    "HistorialPredio",
]
