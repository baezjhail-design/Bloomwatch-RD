"""
Purpose: Public surface of the domain model layer. Import domain types from here
         (`from app.models import Zona, Recomendacion`) so callers do not depend
         on the internal file split.
Inputs:  none.
Outputs: The Pydantic domain models. Layers exchange these models, never loose dicts.
"""
from app.models.estado import Alerta, EstadoZona
from app.models.geografia import Coordenada, Predio, Zona
from app.models.operativo import EventoOperativo
from app.models.recomendacion import Recomendacion
from app.models.remoto import LecturaRemota

__all__ = [
    "Coordenada",
    "Zona",
    "Predio",
    "LecturaRemota",
    "EventoOperativo",
    "EstadoZona",
    "Alerta",
    "Recomendacion",
]
