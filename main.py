"""
Purpose: The single command that runs the whole Bloom Watch RD product for a
         live demo. `python main.py` and nothing else: it makes sure the React
         build exists, serves it plus the API from one FastAPI process on one
         port, seeds the deterministic demo dataset when the store is empty, runs
         the ESP32 field simulator in a background thread, starts uvicorn, and
         opens the app in the default browser. Ctrl+C stops everything cleanly.
Inputs:  environment (via backend app.core.config):
           HOST (default 127.0.0.1), PORT (default 8000),
           DEMO_MODE, DEMO_FREEZE_CLOCK, RUN_SIMULATOR.
         Plus, read here directly:
           OPEN_BROWSER (default "true") -- set "false" for headless / Docker.
Outputs: a running server at http://<host>:<port> (frontend at /, API at /api).
         Exit code 0 on clean shutdown, 1 with an actionable message on failure.

Docker is the backup path (docker-compose.yml wraps this same file); the primary
path is always `python main.py`.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
DIST_DIR = FRONTEND_DIR / "dist"
INDEX_HTML = DIST_DIR / "index.html"
SCRIPTS_DIR = ROOT / "scripts"
SIMULATOR_DIR = ROOT / "simulator"
VENV_PY = BACKEND_DIR / ".venv" / (
    "Scripts/python.exe" if os.name == "nt" else "bin/python"
)

for _p in (BACKEND_DIR, SCRIPTS_DIR, SIMULATOR_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


# --- console helpers ---------------------------------------------------------

def _say(line: str = "") -> None:
    print(line, flush=True)


def _die(title: str, *hints: str) -> "NoReturn":  # type: ignore[name-defined]
    _say()
    _say(f"  x  {title}")
    for hint in hints:
        _say(f"     - {hint}")
    _say()
    raise SystemExit(1)


# --- step 0: run under the backend virtualenv --------------------------

def use_backend_venv() -> None:
    """`python main.py` must run with backend/.venv, which has the dependencies.
    If we were started with a different interpreter, hand off to the venv one
    (via subprocess -- os.execv mangles paths with spaces on Windows) and exit
    with its return code."""
    try:
        current = Path(sys.executable).resolve()
    except Exception:  # noqa: BLE001
        current = None

    if VENV_PY.is_file():
        if current == VENV_PY.resolve():
            return  # already the venv interpreter
        try:
            completed = subprocess.run(
                [str(VENV_PY), str(Path(__file__).resolve()), *sys.argv[1:]]
            )
        except KeyboardInterrupt:
            raise SystemExit(0)
        raise SystemExit(completed.returncode)

    # No venv on this machine: the current interpreter must have the deps itself.
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
    except Exception:  # noqa: BLE001
        _die(
            "No encuentro el entorno virtual del backend (backend/.venv).",
            "Crealo una sola vez y volve a correr `python main.py`:",
            "  cd backend",
            "  python -m venv .venv",
            "  .venv\\Scripts\\pip install -r requirements.txt      (Windows)",
            "  # source .venv/bin/activate && pip install -r requirements.txt   (Linux/Mac)",
        )


# --- step a: frontend build ------------------------------------------------

def ensure_frontend_build() -> None:
    """Use frontend/dist if it is already there; otherwise build it with npm."""
    if INDEX_HTML.is_file():
        _say(f"  ok  frontend    build presente ({DIST_DIR.relative_to(ROOT)})")
        return

    npm = shutil.which("npm")
    if npm is None:
        _die(
            "No hay build del frontend en frontend/dist y no se encontro 'npm'.",
            "Instala Node.js 20+ (incluye npm) y volve a correr 'python main.py', o",
            "copia un frontend/dist ya compilado en otra maquina a esta ruta.",
        )

    if not (FRONTEND_DIR / "node_modules").is_dir():
        _say("  ..  frontend    instalando dependencias (npm ci)")
        if subprocess.run([npm, "ci"], cwd=FRONTEND_DIR).returncode != 0:
            _die(
                "Fallo 'npm ci' en frontend/.",
                "Revisa la salida de npm arriba y tu conexion a internet.",
            )

    _say("  ..  frontend    compilando (npm run build)")
    if subprocess.run([npm, "run", "build"], cwd=FRONTEND_DIR).returncode != 0:
        _die(
            "Fallo la compilacion del frontend (npm run build).",
            "Revisa la salida de npm arriba.",
        )
    if not INDEX_HTML.is_file():
        _die("npm run build termino pero no genero frontend/dist/index.html.")
    _say("  ok  frontend    build generado")


# --- step d: demo data -----------------------------------------------------

def maybe_seed() -> None:
    from app.core.config import settings

    try:
        import seed_demo  # scripts/seed_demo.py

        if settings.DEMO_MODE:
            # In-memory store: seed() is idempotent and fast, so always load it
            # and print the dataset summary for the operator's confidence.
            _say("  ..  datos       cargando dataset de demo")
            seed_demo.seed(verbose=True)
        elif seed_demo.is_empty():
            _say("  ..  datos       base vacia: sembrando dataset de demo")
            seed_demo.seed(verbose=True)
        else:
            _say("  ok  datos       la base ya tiene datos, no se siembra")
    except Exception as exc:  # noqa: BLE001 - surface a clean message, not a trace
        _die(
            f"No se pudo preparar el dataset de demo: {exc}",
            "Con DEMO_MODE=true la demo no necesita Supabase ni internet;",
            "si el error menciona la base, revisa .env o pon DEMO_MODE=true.",
        )


# --- step: port check ----------------------------------------------------

def ensure_port_free(host: str, port: int) -> None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind((host, port))
    except OSError:
        _die(
            f"El puerto {port} ya esta en uso en {host}.",
            "Cerra el proceso que lo ocupa, o corre con otro puerto:",
            f"  PORT=8001 python main.py",
        )
    finally:
        probe.close()


# --- step e: ESP32 simulator --------------------------------------------

def start_simulator(port: int):
    from app.core.config import settings

    if not settings.RUN_SIMULATOR:
        _say("  ..  simulador   RUN_SIMULATOR=false: no se inicia")
        return None
    import esp32_simulator  # simulator/esp32_simulator.py

    key = sorted(settings.device_key_set)[0] if settings.device_key_set else None
    thread, stop_event = esp32_simulator.start_in_thread(
        devices=6,
        interval=6.0,
        url=f"http://127.0.0.1:{port}",
        key=key or "demo-device-key-001",
    )
    _say("  ok  simulador   6 dispositivos ESP32 en un thread (RUN_SIMULATOR)")
    return thread, stop_event


# --- step f: open the app window --------------------------------------

def open_browser_when_ready(url: str, host: str, port: int, enabled: bool) -> None:
    """Wait (in a daemon thread) until uvicorn is accepting connections, then
    open the app in the default browser. No-op when `enabled` is False."""
    if not enabled:
        return
    probe_host = "127.0.0.1" if host == "0.0.0.0" else host

    def _wait_and_open() -> None:
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            try:
                with socket.create_connection((probe_host, port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.25)
        else:
            return
        time.sleep(0.4)  # let the first request render
        try:
            webbrowser.open(url)
            _say(f"  ok  navegador   abriendo {url}")
        except Exception:  # noqa: BLE001 - a missing browser must not crash the demo
            _say(f"  ..  navegador   abrilo a mano: {url}")

    threading.Thread(target=_wait_and_open, name="open-browser", daemon=True).start()


# --- orchestration -------------------------------------------------------

def main() -> int:
    use_backend_venv()  # re-execs under backend/.venv if needed; may not return

    _say()
    _say("  Bloom Watch RD  -  arranque unico")
    _say("  " + "=" * 46)
    ensure_frontend_build()

    try:
        import uvicorn

        from app.core.config import settings
        from app.main import app
    except ModuleNotFoundError as exc:
        _die(
            f"Falta una dependencia del backend: {exc.name}.",
            "Actualiza el entorno virtual:",
            "  backend\\.venv\\Scripts\\pip install -r backend\\requirements.txt",
        )
    except Exception as exc:  # noqa: BLE001
        _die(f"No se pudo cargar la aplicacion: {exc}")

    host = settings.HOST
    port = settings.PORT

    ensure_port_free(host, port)
    maybe_seed()
    sim = start_simulator(port)

    url_host = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
    app_url = f"http://{url_host}:{port}"
    hint = "  (se abre sola en el navegador)" if settings.OPEN_BROWSER else ""
    _say("  " + "-" * 46)
    _say(f"  ->  App:   {app_url}{hint}")
    _say(f"      API:   {app_url}/api/health   ·   docs: {app_url}/docs")
    _say("      Ctrl+C para detener todo.")
    _say("  " + "=" * 46)
    _say()

    open_browser_when_ready(app_url, host, port, settings.OPEN_BROWSER)

    exit_code = 0
    try:
        uvicorn.run(app, host=host, port=port, log_level="info")
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        _say(f"  x  El servidor no pudo arrancar: {exc}")
        exit_code = 1
    finally:
        if sim is not None:
            thread, stop_event = sim
            stop_event.set()
            thread.join(timeout=3.0)
        _say("  ok  apagado limpio. Hasta la proxima.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
