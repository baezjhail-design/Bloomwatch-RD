"""
Purpose: One source of "now" for the analysis engine. A high-stakes live demo
         must render identically on every launch and on any calendar day, so in
         DEMO_MODE with a frozen clock (the default) every score, KPI,
         recommendation and forecast is computed against a single fixed instant.
         Outside demo mode -- or with DEMO_FREEZE_CLOCK=false -- this is just the
         real UTC wall clock.
Inputs:  settings.DEMO_MODE and settings.DEMO_FREEZE_CLOCK (via get_settings()).
Outputs: now() -> a timezone-aware datetime in UTC.

The synthetic world (app.providers._demo_world) counts days from WORLD_EPOCH
(2026-08-01). DEMO_NOW sits 45 days after it, so a frozen demo always has ~30
days of history behind "now" for the History & Trends screen.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import get_settings

# Fixed reference instant for a frozen demo. Kept in UTC and deliberately not
# "today": it is the anchor that makes the demo reproducible.
DEMO_NOW = datetime(2026, 9, 15, 14, 0, tzinfo=timezone.utc)


def now() -> datetime:
    """Current instant for analysis: DEMO_NOW when the demo clock is frozen,
    otherwise the real UTC wall clock."""
    settings = get_settings()
    if settings.DEMO_MODE and settings.DEMO_FREEZE_CLOCK:
        return DEMO_NOW
    return datetime.now(timezone.utc)
