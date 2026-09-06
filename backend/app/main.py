"""
Purpose: The single entry point for the entire Bloom Watch RD product. It builds
         the FastAPI application, enables CORS for local development, serves the
         compiled frontend when a build is present, and can launch itself.
Inputs:  Runtime configuration from app.core.config. Optional compiled frontend
         at <monorepo_root>/frontend/dist.
Outputs: - `app`: the ASGI application, imported by `uvicorn app.main:app`.
         - When run as `python main.py`, a uvicorn server on 0.0.0.0:8000.

Scope of Bloom Watch: it observes, analyses and recommends. It never executes
irrigation; an external system does that.
"""
import sys
from pathlib import Path

# Support both launch styles: `uvicorn app.main:app` (run from backend/) and
# `python app/main.py` (direct execution, which would otherwise not have the
# `app` package on sys.path). This must run before the `app.*` imports below.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.api.health import router as health_router  # noqa: E402
from app.api.providers import router as providers_router  # noqa: E402
from app.core.config import settings  # noqa: E402

app = FastAPI(
    title="Bloom Watch RD",
    version="2.0.0",
    description=(
        "Remote crop visibility add-on for an external automated irrigation "
        "system. Bloom Watch observes, analyses and recommends; it does not "
        "control irrigation."
    ),
)

# CORS: open to any localhost / 127.0.0.1 port for local frontend development.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(providers_router)

# Serve the built frontend at "/" when it exists. Completed in Phase 8; harmless
# to leave wired now because the mount only happens if the directory is present.
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    _reload = settings.ENV.lower() in {"dev", "development", "local"}
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=_reload)
