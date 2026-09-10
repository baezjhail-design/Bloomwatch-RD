"""
Purpose: The single command that runs the whole Bloom Watch RD product for a
         live demo. `python main.py` and nothing else: it rebuilds the React
         bundle when frontend/src changed since the last build, serves it plus
         the API from one FastAPI process on one port, seeds the deterministic
         demo dataset when the store is empty, runs the ESP32 field simulator
         in a background thread, starts uvicorn in a background thread, and
         opens the app in a native application window (pywebview). Closing the
         window or Ctrl+C stops everything cleanly.
Inputs:  environment (via backend app.core.config):
           HOST (default 127.0.0.1), PORT (default 8000),
           DEMO_MODE, DEMO_FREEZE_CLOCK, RUN_SIMULATOR, APP_WINDOW,
           OPEN_BROWSER (default true) -- used only when APP_WINDOW is false,
           FORCE_REBUILD (default false) -- always rebuild the frontend.
         Nothing is read from the raw environment here directly.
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
    """Rebuild frontend/dist when it is missing or older than frontend/src;
    otherwise serve what is there. FORCE_REBUILD=true always rebuilds. When a
    rebuild is wanted but npm is absent, serve the committed dist if it exists
    (a clean machine with no Node still runs the demo) and only fail when there
    is genuinely nothing to serve."""
    from app.core.config import settings
    from app.core.frontend_build import dist_is_stale, write_build_stamp

    forced = settings.FORCE_REBUILD
    if INDEX_HTML.is_file() and not forced and not dist_is_stale(FRONTEND_DIR):
        _say(f"  ok  frontend    build al dia ({DIST_DIR.relative_to(ROOT)})")
        return

    npm = shutil.which("npm")
    if npm is None:
        if INDEX_HTML.is_file():
            _say(
                "  ..  frontend    no se encontro 'npm'; sirvo el dist existente "
                "(puede estar desactualizado)"
            )
            return
        _die(
            "El build del frontend falta o quedo desactualizado y no se encontro 'npm'.",
            "Instala Node.js 20+ (incluye npm) y volve a correr 'python main.py', o",
            "copia un frontend/dist ya compilado (con su .build-stamp) desde otra maquina.",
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
    write_build_stamp(FRONTEND_DIR)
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

def _to_browser(url: str) -> None:
    """Open `url` in the system browser. A host with no browser must not crash
    the demo, so a failure just prints the URL to open by hand."""
    try:
        webbrowser.open(url)
        _say(f"  ok  navegador   abriendo {url}")
    except Exception:  # noqa: BLE001 - a missing browser must not crash the demo
        _say(f"  ..  navegador   abrilo a mano: {url}")


def _run_desktop_window(url: str) -> str:
    """Open the product in a native window; fall back to the browser if the
    platform webview is unavailable. Blocks until the window is closed.
    Returns the outcome from open_native_window: "window" (a window was shown
    and closed) or "fallback" (no window; the browser was opened instead, so
    the caller must keep the server running for that tab)."""
    from app.core.launcher import open_native_window

    def _on_fallback(u: str) -> None:
        _say(f"  ..  ventana     webview no disponible; abro el navegador: {u}")
        _to_browser(u)

    outcome = open_native_window(url, on_fallback=_on_fallback)
    if outcome == "window":
        _say("  ok  ventana     Bloom Watch RD (cerrala para apagar todo)")
    return outcome


# --- orchestration -------------------------------------------------------

def main() -> int:
    use_backend_venv()  # re-execs under backend/.venv if needed; may not return

    _say()
    _say("  Bloom Watch RD  -  arranque unico")
    _say("  " + "=" * 46)
    ensure_frontend_build()

    try:
        # imported only to fail fast with an actionable message if the backend deps are missing
        import uvicorn  # noqa: F401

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

    # Everything below runs inside the try so the finally cleans up on a
    # KeyboardInterrupt during the ~20 s wait_until_serving probe, and on the
    # _die() paths (their SystemExit still runs finally).
    server = None
    server_thread = None
    exit_code = 0
    try:
        url_host = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
        app_url = f"http://{url_host}:{port}"

        from app.core.launcher import (
            build_server,
            resolve_ui_mode,
            wait_until_serving,
        )

        ui_mode = resolve_ui_mode(
            app_window=settings.APP_WINDOW, open_browser=settings.OPEN_BROWSER
        )
        hint = {
            "window": "  (se abre en una ventana de aplicacion)",
            "browser": "  (se abre sola en el navegador)",
            "headless": "  (headless: abrilo a mano)",
        }[ui_mode]
        _say("  " + "-" * 46)
        _say(f"  ->  App:   {app_url}{hint}")
        _say(f"      API:   {app_url}/api/health   .   docs: {app_url}/docs")
        # TODO: reliable in-window Ctrl+C needs a pywebview-side signal handler;
        # untested on the target box, so we only adjust the wording here.
        if ui_mode == "window":
            _say("      Cerra la ventana (o Ctrl+C) para detener todo.")
        else:
            _say("      Ctrl+C para detener todo.")
        _say("  " + "=" * 46)
        _say()

        server = build_server(app, host, port)
        server_thread = threading.Thread(
            target=server.run, name="uvicorn", daemon=True
        )
        server_thread.start()

        if not wait_until_serving(host, port, timeout=20.0):
            if not server_thread.is_alive():
                # uvicorn calls sys.exit() on a bind/startup failure; the
                # SystemExit is swallowed in the thread, so it just dies.
                _die(
                    "El servidor termino antes de aceptar conexiones.",
                    "Revisa el log de uvicorn arriba.",
                )
            _die("El servidor no acepto conexiones en 20 s.")

        if ui_mode == "window":
            if _run_desktop_window(app_url) == "fallback":
                server_thread.join()  # window never opened; keep serving the browser tab
        elif ui_mode == "browser":
            _to_browser(app_url)
            server_thread.join()
        else:
            server_thread.join()
    except KeyboardInterrupt:
        pass
    finally:
        if server is not None:
            server.should_exit = True
        if server_thread is not None:
            server_thread.join(timeout=5.0)
        if sim is not None:
            thread, stop_event = sim
            stop_event.set()
            thread.join(timeout=3.0)
        _say("  ok  apagado limpio. Hasta la proxima.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
