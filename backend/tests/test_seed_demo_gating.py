"""
Purpose: seed_demo.seed() must not write anything when DEMO_MODE is false and
         SEED_DEMO_TO_SUPABASE is not set -- production must never be seeded by
         a stray launcher run.
Inputs:  DEMO_MODE / SEED_DEMO_TO_SUPABASE via the environment; the settings
         cache is cleared around each case.
Outputs: pytest assertions.
"""
import sys
from pathlib import Path

import pytest

_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import seed_demo  # noqa: E402  (scripts/ is a sibling of backend/)
from app.core.config import get_settings  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_settings(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.delenv("SEED_DEMO_TO_SUPABASE", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_seed_is_noop_outside_demo(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    get_settings.cache_clear()
    result = seed_demo.seed(verbose=False)
    assert result.get("skipped") is True


def test_seed_runs_when_demo_mode(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    get_settings.cache_clear()
    result = seed_demo.seed(verbose=False)
    assert result.get("skipped") is not True
    assert result["zonas"] > 0
