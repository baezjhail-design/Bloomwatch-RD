"""
Purpose: The shared deterministic "world" behind the demo providers. Both the
         demo remote provider and the mock operational provider read from here,
         so their outputs stay mutually consistent (soil moisture really does
         fall when this irrigation schedule shows no recent watering).
Inputs:  zona ids and day indices measured from WORLD_EPOCH.
Outputs: a reproducible irrigation schedule and seeded pseudo-random values.

Every function here is a pure function of its arguments: the same inputs always
produce the same number, independent of any query window. That is what makes the
demos and tests reproducible.
"""
from __future__ import annotations

import hashlib
import math
import random
from datetime import datetime, timedelta, timezone

# Single fixed seed for the whole synthetic world.
WORLD_SEED = 20260901
WORLD_EPOCH = datetime(2026, 8, 1, 0, 0, tzinfo=timezone.utc)

# Range over which irrigation schedules are materialised (days from WORLD_EPOCH).
_SCHEDULE_FROM_DAY = -12
_SCHEDULE_TO_DAY = 420


def _seed(token: str) -> int:
    digest = hashlib.sha256(f"{WORLD_SEED}:{token}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def rng(token: str) -> random.Random:
    """A deterministic RNG bound to `token` (typically 'zona_id|purpose|day')."""
    return random.Random(_seed(token))


def day_index(ts: datetime) -> int:
    """Whole days from WORLD_EPOCH to `ts`."""
    return int((ts - WORLD_EPOCH).total_seconds() // 86_400)


def timestamp_for_day(day_idx: int, hour: int = 12) -> datetime:
    return WORLD_EPOCH + timedelta(days=day_idx, hours=hour)


def irrigation_schedule(zona_id: str) -> list[int]:
    """
    Day indices on which the external system irrigated this zone. Roughly every
    3-5 days, with a per-zone starting offset and jitter. Deterministic.
    """
    generator = rng(f"{zona_id}|irrigation")
    days: list[int] = []
    day = _SCHEDULE_FROM_DAY + generator.randint(0, 3)
    while day <= _SCHEDULE_TO_DAY:
        days.append(day)
        day += generator.randint(3, 5)
    return days


def days_since_irrigation(zona_id: str, day_idx: int) -> int:
    """How many days before `day_idx` the zone was last irrigated (>= 0)."""
    prior = [day for day in irrigation_schedule(zona_id) if day <= day_idx]
    if not prior:
        return 7
    return day_idx - prior[-1]


def noise(zona_id: str, day_idx: int, field: str, sigma: float) -> float:
    """Gaussian noise that depends only on (zona, day, field), not on call order."""
    return rng(f"{zona_id}|{day_idx}|{field}").gauss(0.0, sigma)


def seasonal(day_idx: int) -> float:
    """Slow annual wave plus a short weekly wobble. Range about [-1.3, 1.3]."""
    annual = math.sin(2 * math.pi * day_idx / 365.0)
    weekly = 0.3 * math.sin(2 * math.pi * day_idx / 7.0)
    return annual + weekly


def diurnal(hour: int) -> float:
    """Within-day cycle, peak mid-afternoon. Range [-1, 1]."""
    return math.sin(2 * math.pi * (hour - 9) / 24.0)


def zone_ndvi_baseline(zona_id: str) -> float:
    return rng(f"{zona_id}|ndvi-baseline").uniform(0.55, 0.78)


def zone_ndvi_trend_per_day(zona_id: str) -> float:
    """Small linear NDVI drift per day, unique per zone (can be negative)."""
    return rng(f"{zona_id}|ndvi-trend").uniform(-0.0020, 0.0020)
