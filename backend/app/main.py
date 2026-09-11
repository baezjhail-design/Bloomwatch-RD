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

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.api.automatizacion import router as automatizacion_router  # noqa: E402
from app.api.configuracion import router as configuracion_router  # noqa: E402
from app.api.health import router as health_router  # noqa: E402
from app.api.historial import router as historial_router  # noqa: E402
from app.api.inteligencia import router as inteligencia_router  # noqa: E402
from app.api.mapa import router as mapa_router  # noqa: E402
from app.api.monitoreo import router as monitoreo_router  # noqa: E402
from app.api.providers import router as providers_router  # noqa: E402
from app.api.render_telemetry import router as render_telemetry_router  # noqa: E402
from app.api.riesgos import router as riesgos_router  # noqa: E402
from app.api.scada import router as scada_router  # noqa: E402
from app.api.telemetry import router as telemetry_router  # noqa: E402
from app.api.terrenos import router as terrenos_router  # noqa: E402
from app.access.router import router as access_router  # noqa: E402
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
app.include_router(telemetry_router)
app.include_router(render_telemetry_router)
app.include_router(scada_router)
app.include_router(inteligencia_router)
app.include_router(historial_router)
app.include_router(automatizacion_router)
app.include_router(configuracion_router)
app.include_router(terrenos_router)
app.include_router(mapa_router)
app.include_router(access_router)
app.include_router(riesgos_router)
app.include_router(monitoreo_router)

# Serve the built React frontend from the same process at "/". Every route that
# is not an API call and not a real file falls through to index.html, so the
# client-side router keeps working when a deep link is refreshed (no 404).
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
_FRONTEND_INDEX = _FRONTEND_DIST / "index.html"

if _FRONTEND_INDEX.is_file():
    _ASSETS_DIR = _FRONTEND_DIST / "assets"
    if _ASSETS_DIR.is_dir():
        app.mount(
            "/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets"
        )

    @app.get("/", include_in_schema=False)
    def _spa_index() -> FileResponse:
        return FileResponse(_FRONTEND_INDEX)

    @app.get("/{full_path:path}", include_in_schema=False)
    def _spa_fallback(full_path: str) -> FileResponse:
        # Never let the catch-all answer for the API surface.
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (_FRONTEND_DIST / full_path).resolve()
        if (
            _FRONTEND_DIST in candidate.parents
            and candidate.is_file()
        ):
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_INDEX)


if __name__ == "__main__":
    import uvicorn

    _reload = settings.ENV.lower() in {"dev", "development", "local"}
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=_reload)
