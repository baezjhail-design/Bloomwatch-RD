"""
Purpose: Public surface of the data-access layer.
Inputs:  none.
Outputs: The Supabase client accessor and the repository factories. Import from
         here (`from app.db import get_predio_repository`) rather than from the
         internal modules.
"""
from app.db.client import get_supabase
from app.db.repositories import (
    PredioRepository,
    TimeSeriesRepository,
    get_evento_operativo_repository,
    get_lectura_remota_repository,
    get_predio_repository,
)

__all__ = [
    "get_supabase",
    "TimeSeriesRepository",
    "PredioRepository",
    "get_lectura_remota_repository",
    "get_evento_operativo_repository",
    "get_predio_repository",
]
