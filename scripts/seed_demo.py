"""
Purpose: Load the deterministic demo dataset for a live presentation -- a
         Dominican Cibao-valley tobacco farm: "Finca Demo Tabacalera BloomWatch
         RD", ~84 ha, a 6x4 grid of 24 zones (A1..F4), with 30 days of synthetic
         history ending at app.core.clock.DEMO_NOW. The final state distribution
         is deliberately uneven -- most zones optimal, ~7 under watch, ~3
         critical -- so the SCADA map tells a story. Fixed seed: identical every
         run.
Inputs:  none (reads app.core.config settings). Honours DEMO_MODE:
           - DEMO_MODE=true  -> materialise the 30-day series in the in-memory
             repositories so the product has data with no database.
           - DEMO_MODE=false -> upsert the predio + zones and insert the 30-day
             series into the configured Supabase project.
Outputs: - seed()      -> dict summary (predio, hectares, zone counts, state
                          distribution, series/event counts).
         - is_empty()  -> bool, used by the launcher to decide whether to seed.
         - CLI: `python scripts/seed_demo.py` prints the summary table.
"""
from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

# scripts/ lives beside backend/, not inside it: put the backend package on the
# path so `app.*` imports resolve when this file is run directly.
_BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.core import clock  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.demo_data import DEMO_PREDIO_ID, build_demo_predio  # noqa: E402
from app.db.repositories import (  # noqa: E402
    get_evento_operativo_repository,
    get_lectura_remota_repository,
    get_predio_repository,
)
from app.providers.demo_remote import DemoRemoteProvider  # noqa: E402
from app.providers.mock_operational import MockOperationalProvider  # noqa: E402
from app.services import scada_service  # noqa: E402

# 30 days of history behind the frozen "now".
_HISTORY_DAYS = 30


def _window() -> tuple:
    hasta = clock.now()
    return hasta - timedelta(days=_HISTORY_DAYS), hasta


def is_empty() -> bool:
    """True when the demo predio has no readings stored yet -- the launcher's
    signal to run seed(). In DEMO_MODE the in-memory repository seeds lazily on
    first read, so a fresh process reports empty until seed() materialises it."""
    predio = get_predio_repository().get(DEMO_PREDIO_ID)
    if predio is None or not predio.zonas:
        return True
    desde, hasta = _window()
    first_zone = predio.zonas[0].id
    return not get_lectura_remota_repository().list_by_zone(first_zone, desde, hasta)


def seed(*, verbose: bool = True) -> dict:
    """Load (or reload) the demo dataset. Idempotent: safe to call repeatedly.
    No-op outside DEMO_MODE unless SEED_DEMO_TO_SUPABASE is explicitly set, so a
    stray launcher run can never seed a production database."""
    settings = get_settings()
    if not (settings.DEMO_MODE or settings.SEED_DEMO_TO_SUPABASE):
        if verbose:
            print("  ..  datos       seed omitido: DEMO_MODE=false", flush=True)
        return {"skipped": True}
    predio = build_demo_predio()
    desde, hasta = _window()

    remote = DemoRemoteProvider()
    operational = MockOperationalProvider()
    zona_ids = [z.id for z in predio.zonas]
    lecturas = remote.get_readings(zona_ids, desde, hasta)
    eventos = operational.get_events(zona_ids, desde, hasta)

    if not settings.DEMO_MODE:
        # Real database: upsert the farm and push the synthetic history.
        get_predio_repository().upsert(predio)
        get_lectura_remota_repository().insert_many(lecturas)
        get_evento_operativo_repository().insert_many(eventos)
    else:
        # In-memory backend: force every zone's lazy seed to materialise now so
        # the first request is already warm.
        lectura_repo = get_lectura_remota_repository()
        evento_repo = get_evento_operativo_repository()
        for zona_id in zona_ids:
            lectura_repo.list_by_zone(zona_id, desde, hasta)
            evento_repo.list_by_zone(zona_id, desde, hasta)

    grid = scada_service.get_grid(DEMO_PREDIO_ID, remote, operational, now=hasta)
    distribucion: dict[str, int] = {"optimo": 0, "atencion": 0, "critico": 0}
    for zona in grid.zonas:
        distribucion[zona.estado.estado] += 1

    summary = {
        "predio": predio.nombre,
        "predio_id": predio.id,
        "cultivo": predio.cultivo,
        "hectareas": predio.superficie_ha,
        "zonas": len(predio.zonas),
        "ventana_dias": _HISTORY_DAYS,
        "desde": desde.date().isoformat(),
        "hasta": hasta.date().isoformat(),
        "lecturas": len(lecturas),
        "eventos": len(eventos),
        "distribucion": distribucion,
        "destino": "supabase" if not settings.DEMO_MODE else "memoria",
    }
    if verbose:
        _print_summary(summary)
    return summary


def _print_summary(s: dict) -> None:
    print("  Bloom Watch RD - datos de demo cargados")
    print("  " + "-" * 44)
    print(f"  Predio       {s['predio']}")
    print(f"  Cultivo      {s['cultivo']}  ({s['hectareas']} ha, {s['zonas']} zonas)")
    print(f"  Historia     {s['ventana_dias']} dias  ({s['desde']} -> {s['hasta']})")
    print(f"  Series       {s['lecturas']} lecturas, {s['eventos']} eventos operativos")
    d = s["distribucion"]
    print(
        f"  Estado       {d['optimo']} optimo / {d['atencion']} atencion / "
        f"{d['critico']} critico"
    )
    print(f"  Destino      {s['destino']}")
    print("  " + "-" * 44)


if __name__ == "__main__":
    seed()
