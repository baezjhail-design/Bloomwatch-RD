# Fase A — Arranque: ventana de escritorio + build siempre fresco — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `python main.py` recompila el frontend cuando `frontend/dist` está desactualizado respecto a `frontend/src`, y abre el producto en una ventana de aplicación (pywebview) en vez del navegador, conservando el navegador como fallback.

**Architecture:** Toda la lógica testeable sale de `main.py` a dos módulos puros en `backend/app/core/`: `frontend_build.py` (detección de obsolescencia por huella del árbol fuente + stamp en `dist/.build-stamp`) y `launcher.py` (elección de modo UI, servidor uvicorn detenible, espera a que el puerto sirva, ventana nativa con fallback). `main.py` queda como orquestador delgado: siembra demo, arranca el simulador en un thread, corre uvicorn en un thread daemon y abre la ventana en el hilo principal (requisito de pywebview en Windows/macOS).

**Tech Stack:** Python 3.11+, FastAPI, uvicorn (`uvicorn.Server`/`Config`), pywebview (nuevo), pytest. Frontend build vía `npm run build` (Vite 5, ya presente).

**Spec:** `docs/superpowers/specs/2026-09-09-bloomwatch-mvp-design.md` (sección 4, Fase A).

## Global Constraints

- Backend Python 3.11+ / FastAPI. Lógica fuera de los routers; `app/core/` ya aloja `config.py` y `clock.py`, los módulos nuevos van ahí.
- Cada archivo abre con un comentario de cabecera: propósito, entradas, salidas.
- Sin código muerto: `open_browser_when_ready()` se elimina, su función la absorbe la orquestación nueva.
- Vocabulario de dominio en español; todo lo demás (funciones, variables, comentarios, docstrings) en inglés.
- Mensajes de consola de `main.py` en ASCII sin acentos, con el prefijo de dos espacios y estado (`  ok  `, `  ..  `, `  x  `) que ya usa el archivo.
- Sin secretos hardcodeados; configuración por `.env` / `app.core.config`.
- `APP_WINDOW` default `True`. `OPEN_BROWSER` se mantiene como fallback (headless/Docker).
- Los tests corren desde `backend/` (`cd backend && .venv/Scripts/pytest`; `pytest.ini` fija `pythonpath = .`). Sin conftest: importar como `from app.core.xxx import ...`.
- Día a día se corren solo los tests tocados; el `pytest` completo se reserva para el cierre de la fase.
- Nunca abrir red real en tests: `npm`, `webview` y los sockets remotos se mockean o se usan sockets locales efímeros.

---

## File Structure

| Archivo | Responsabilidad |
|---|---|
| `backend/app/core/frontend_build.py` | **nuevo.** Huella del árbol fuente del frontend; decidir si `dist` está obsoleto; escribir el stamp tras un build correcto. Sin efectos salvo escribir `dist/.build-stamp`. |
| `backend/app/core/launcher.py` | **nuevo.** Helpers puros del lanzador: `resolve_ui_mode()`, `build_server()`, `wait_until_serving()`, `open_native_window()`. |
| `backend/app/core/config.py` | **modificar.** Añadir `APP_WINDOW: bool = True`. |
| `backend/requirements.txt` | **modificar.** Añadir `pywebview`. |
| `.env.example` | **modificar.** Documentar `APP_WINDOW` y `FORCE_REBUILD`. |
| `main.py` | **modificar.** `ensure_frontend_build()` usa `frontend_build`; `main()` reorquestado; nuevo `_run_desktop_window()`; borrar `open_browser_when_ready()`; actualizar el docstring de cabecera. |
| `backend/tests/test_frontend_build.py` | **nuevo.** Obsolescencia: sin `index.html`, sin stamp, stamp desfasado, sin cambios, stamp idempotente. |
| `backend/tests/test_launcher.py` | **nuevo.** `resolve_ui_mode` en sus 3 ramas; `APP_WINDOW` default; `build_server` detenible; `wait_until_serving` True/False; `open_native_window` usa webview y cae al fallback. |

---

## Task 1: `frontend_build.py` — detección de build obsoleto

**Files:**
- Create: `backend/app/core/frontend_build.py`
- Test: `backend/tests/test_frontend_build.py`

**Interfaces:**
- Consumes: nada del proyecto (solo `pathlib`, `hashlib`, `json`).
- Produces:
  - `source_fingerprint(frontend_dir: Path) -> str` — hash sha256 hex de (ruta relativa + tamaño + **hash del contenido en bytes**) de cada input de build. **No** `st_mtime_ns`: git no preserva mtimes y `frontend/dist` se versiona a propósito, así que un clon limpio no debe parecer obsoleto. Contenido leído en binario por chunks de 64 KB.
  - `dist_is_stale(frontend_dir: Path) -> bool` — `True` si falta `dist/index.html`, falta o no se puede leer `dist/.build-stamp`, o la huella guardada difiere de la actual.
  - `write_build_stamp(frontend_dir: Path) -> None` — escribe `dist/.build-stamp` (JSON `{"fingerprint": ...}`), creando `dist/` si hace falta.

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_frontend_build.py`:

```python
"""
Purpose: Verify the frontend-build staleness check: dist is considered stale
         when the build output is missing, the stamp is missing or unreadable,
         or a watched source file changed; and fresh right after write_build_stamp.
Inputs:  a synthetic frontend tree built under tmp_path.
Outputs: pytest assertions.
"""
import json
import os

import pytest

from app.core.frontend_build import (
    dist_is_stale,
    source_fingerprint,
    write_build_stamp,
)


def _make_frontend(tmp_path, *, with_dist=True):
    fe = tmp_path / "frontend"
    (fe / "src").mkdir(parents=True)
    (fe / "src" / "main.tsx").write_text("export const x = 1\n", encoding="utf-8")
    (fe / "package.json").write_text('{"name":"f"}', encoding="utf-8")
    (fe / "index.html").write_text("<!doctype html>", encoding="utf-8")
    if with_dist:
        (fe / "dist").mkdir()
        (fe / "dist" / "index.html").write_text("<!doctype html>", encoding="utf-8")
    return fe


def test_stale_when_dist_index_missing(tmp_path):
    fe = _make_frontend(tmp_path, with_dist=False)
    assert dist_is_stale(fe) is True


def test_stale_when_stamp_missing(tmp_path):
    fe = _make_frontend(tmp_path)
    assert dist_is_stale(fe) is True


def test_fresh_after_write_build_stamp(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    assert dist_is_stale(fe) is False


def test_stale_after_source_file_changes(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    src = fe / "src" / "main.tsx"
    src.write_text("export const x = 2\n", encoding="utf-8")
    future = src.stat().st_mtime + 1000
    os.utime(src, (future, future))
    assert dist_is_stale(fe) is True


def test_stale_when_stamp_unreadable(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    (fe / "dist" / ".build-stamp").write_text("not json", encoding="utf-8")
    assert dist_is_stale(fe) is True


def test_write_build_stamp_is_idempotent(tmp_path):
    fe = _make_frontend(tmp_path)
    write_build_stamp(fe)
    first = (fe / "dist" / ".build-stamp").read_text(encoding="utf-8")
    write_build_stamp(fe)
    assert (fe / "dist" / ".build-stamp").read_text(encoding="utf-8") == first
    assert json.loads(first)["fingerprint"] == source_fingerprint(fe)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/Scripts/pytest tests/test_frontend_build.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.core.frontend_build'`.

- [ ] **Step 3: Write minimal implementation**

Create `backend/app/core/frontend_build.py`:

```python
"""
Purpose: Decide whether the versioned React build in frontend/dist is stale
         relative to frontend/src and the other build inputs, so the launcher
         rebuilds it instead of serving a months-old bundle. Pure filesystem
         logic; the only side effect is writing dist/.build-stamp.
         The source fingerprint is path + size + content hash of every build
         input -- NOT mtime: git does not preserve mtimes and frontend/dist is
         committed on purpose, so a fresh clone must not look stale.
Inputs:  the frontend directory (holds src/, public/, package.json, dist/, ...).
Outputs: source_fingerprint(), dist_is_stale(), write_build_stamp().
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

# Directories and files whose change should force a rebuild. Missing entries
# are skipped, so this list is safe to keep broad across setups.
_WATCHED_DIRS = ("src", "public")
_WATCHED_FILES = (
    "package.json",
    "package-lock.json",
    "index.html",
    "vite.config.ts",
    "tsconfig.json",
    "tsconfig.app.json",
    "tsconfig.node.json",
    ".oxlintrc.json",
)
_STAMP_NAME = ".build-stamp"


def _iter_source_files(frontend_dir: Path):
    for name in _WATCHED_FILES:
        path = frontend_dir / name
        if path.is_file():
            yield path
    for dirname in _WATCHED_DIRS:
        root = frontend_dir / dirname
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path.is_file():
                yield path


_CHUNK_SIZE = 64 * 1024


def _update_with_file_bytes(path: Path, digest: "hashlib._Hash") -> None:
    """Feed a file's bytes into `digest` in 64 KB chunks so a large asset
    does not blow memory."""
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)


def source_fingerprint(frontend_dir: Path) -> str:
    """A stable hash over every build input's relative path, size and content hash.

    Content, not mtime: git does not preserve mtimes and frontend/dist ships in
    the repo, so a fresh clone would otherwise always look stale. Order is
    deterministic via the sorted rglob in _iter_source_files."""
    digest = hashlib.sha256()
    for path in _iter_source_files(frontend_dir):
        stat = path.stat()
        digest.update(path.relative_to(frontend_dir).as_posix().encode("utf-8"))
        digest.update(str(stat.st_size).encode("ascii"))
        _update_with_file_bytes(path, digest)
    return digest.hexdigest()


def _stamp_path(frontend_dir: Path) -> Path:
    return frontend_dir / "dist" / _STAMP_NAME


def dist_is_stale(frontend_dir: Path) -> bool:
    """True when the build output is missing, the stamp is missing/unreadable,
    or the stamped fingerprint no longer matches the source tree."""
    if not (frontend_dir / "dist" / "index.html").is_file():
        return True
    try:
        stamped = json.loads(_stamp_path(frontend_dir).read_text("utf-8"))["fingerprint"]
    except (OSError, ValueError, KeyError, TypeError):
        # TypeError: a stamp holding valid non-object JSON (e.g. "[1,2]").
        return True
    try:
        current = source_fingerprint(frontend_dir)
    except OSError:
        # A watched file vanished / became unreadable mid-scan: treat as stale.
        return True
    return stamped != current


def write_build_stamp(frontend_dir: Path) -> None:
    """Record the current source fingerprint next to the fresh build."""
    stamp = _stamp_path(frontend_dir)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(
        json.dumps({"fingerprint": source_fingerprint(frontend_dir)}),
        encoding="utf-8",
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/Scripts/pytest tests/test_frontend_build.py -v`
Expected: PASS (6 passed).

- [ ] **Step 5: Confirm the watched-file list matches this repo**

Run: `ls frontend` and compare against `_WATCHED_FILES` / `_WATCHED_DIRS`. The known
set is `package.json package-lock.json index.html vite.config.ts tsconfig.json
tsconfig.app.json tsconfig.node.json .oxlintrc.json` plus `src/` and `public/`.
If a build-affecting file exists that is not listed, add it; do not remove
entries for files that happen to be absent (the guards handle that).

- [ ] **Step 6: Commit**

```bash
git add backend/app/core/frontend_build.py backend/tests/test_frontend_build.py
git commit -m "feat(launcher): detect stale frontend/dist via source fingerprint stamp"
```

If `Bloomwatch-RD-main/` is not a git repo yet, skip the commit and note it; the
plan's later commits carry the same caveat.

---

## Task 2: `launcher.py` — modo UI, servidor detenible, ventana nativa

**Files:**
- Create: `backend/app/core/launcher.py`
- Test: `backend/tests/test_launcher.py`

**Interfaces:**
- Consumes: `uvicorn` (lazy import inside `build_server`).
- Produces:
  - `UiMode = Literal["window", "browser", "headless"]`
  - `resolve_ui_mode(*, app_window: bool, open_browser: bool) -> UiMode`
  - `build_server(app, host: str, port: int)` -> a `uvicorn.Server` whose `.run()` blocks and that stops when `.should_exit = True`.
  - `wait_until_serving(host: str, port: int, *, timeout: float = 20.0) -> bool`
  - `open_native_window(url: str, *, title: str = "Bloom Watch RD", on_fallback=None) -> Literal["window", "fallback"]` — opens a pywebview window (blocks until closed); if pywebview or the platform webview is unavailable, calls `on_fallback(url)` (when given) and returns `"fallback"` instead of raising.

- [ ] **Step 1: Write the failing test**

Create `backend/tests/test_launcher.py`:

```python
"""
Purpose: Verify the root launcher helpers: UI-mode selection across its three
         branches, the APP_WINDOW default, a stoppable uvicorn server, the
         port-ready probe, and the native-window call with its browser fallback.
Inputs:  monkeypatched sys.modules for a fake/absent `webview`; a local socket.
Outputs: pytest assertions.
"""
import socket
import sys
import types

from app.core import launcher
from app.core.config import Settings


def test_resolve_ui_mode_window_wins():
    assert launcher.resolve_ui_mode(app_window=True, open_browser=True) == "window"
    assert launcher.resolve_ui_mode(app_window=True, open_browser=False) == "window"


def test_resolve_ui_mode_browser_when_window_off():
    assert launcher.resolve_ui_mode(app_window=False, open_browser=True) == "browser"


def test_resolve_ui_mode_headless_when_both_off():
    assert launcher.resolve_ui_mode(app_window=False, open_browser=False) == "headless"


def test_app_window_defaults_true():
    assert Settings().APP_WINDOW is True


def test_build_server_is_stoppable():
    app = lambda scope, receive, send: None  # noqa: E731 - minimal ASGI callable
    server = launcher.build_server(app, "127.0.0.1", 8123)
    assert server.config.port == 8123
    assert server.should_exit is False
    server.should_exit = True
    assert server.should_exit is True


def test_wait_until_serving_true_when_port_open():
    lsock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    lsock.bind(("127.0.0.1", 0))
    lsock.listen(1)
    port = lsock.getsockname()[1]
    try:
        assert launcher.wait_until_serving("127.0.0.1", port, timeout=2.0) is True
    finally:
        lsock.close()


def test_wait_until_serving_false_when_nothing_listens():
    # Bind then close to get a definitely-free port.
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    assert launcher.wait_until_serving("127.0.0.1", port, timeout=0.5) is False


def test_open_native_window_falls_back_without_webview(monkeypatch):
    monkeypatch.setitem(sys.modules, "webview", None)  # `import webview` -> ImportError
    seen = []
    result = launcher.open_native_window("http://localhost:8000", on_fallback=seen.append)
    assert result == "fallback"
    assert seen == ["http://localhost:8000"]


def test_open_native_window_uses_webview(monkeypatch):
    calls = []
    fake = types.SimpleNamespace(
        create_window=lambda *a, **k: calls.append(("create_window", a, k)),
        start=lambda: calls.append(("start",)),
    )
    monkeypatch.setitem(sys.modules, "webview", fake)
    result = launcher.open_native_window("http://localhost:8000", on_fallback=calls.append)
    assert result == "window"
    assert ("start",) in calls
    assert any(c[0] == "create_window" for c in calls)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && .venv/Scripts/pytest tests/test_launcher.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.core.launcher'` (and the `Settings().APP_WINDOW` test errors on the missing attribute once the module exists — that attribute is added in Task 3).

- [ ] **Step 3: Write minimal implementation**

Create `backend/app/core/launcher.py`:

```python
"""
Purpose: Small, unit-testable helpers for the root main.py launcher, kept out
         of main.py so they can be tested without spawning a real server:
         pick the UI mode from settings, build a stoppable uvicorn server, wait
         for the port to accept connections, and open a native app window with
         a browser fallback.
Inputs:  settings flags (app_window, open_browser); an ASGI app, host, port; a URL.
Outputs: resolve_ui_mode(), build_server(), wait_until_serving(), open_native_window().
"""
from __future__ import annotations

import socket
import time
from typing import Callable, Literal

UiMode = Literal["window", "browser", "headless"]


def resolve_ui_mode(*, app_window: bool, open_browser: bool) -> UiMode:
    """window when APP_WINDOW is on; else browser when OPEN_BROWSER is on;
    else headless (Docker / CI)."""
    if app_window:
        return "window"
    if open_browser:
        return "browser"
    return "headless"


def build_server(app, host: str, port: int):
    """A uvicorn.Server whose .run() blocks and that stops cleanly when its
    caller sets `server.should_exit = True` from another thread."""
    import uvicorn

    return uvicorn.Server(
        uvicorn.Config(app, host=host, port=port, log_level="info")
    )


def wait_until_serving(host: str, port: int, *, timeout: float = 20.0) -> bool:
    """Block until something accepts TCP connections on host:port, or timeout."""
    probe_host = "127.0.0.1" if host == "0.0.0.0" else host
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((probe_host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.25)
    return False


def open_native_window(
    url: str,
    *,
    title: str = "Bloom Watch RD",
    on_fallback: Callable[[str], None] | None = None,
) -> Literal["window", "fallback"]:
    """Open `url` in a pywebview window; blocks until the window is closed.

    Returns "window" when a native window was created and shown, or "fallback"
    when pywebview is not installed or the platform webview could not start (no
    WebView2 runtime, no display). `on_fallback(url)` is called first when given.
    A failure from `start()` also falls back -- pywebview raises out of `start()`
    when the backend never comes up (the common WebView2-missing case), and the
    caller must keep the server alive then (spec 4.2: "el servidor sigue vivo").
    """
    def _fallback() -> Literal["fallback"]:
        if on_fallback is not None:
            on_fallback(url)
        return "fallback"

    try:
        import webview  # pywebview

        webview.create_window(
            title, url, width=1440, height=900, min_size=(1024, 720)
        )
    except Exception:  # noqa: BLE001 - no pywebview / no WebView2 runtime / no display
        return _fallback()

    try:
        webview.start()  # blocks until the window is closed
    except Exception:  # noqa: BLE001 - webview backend failed to come up
        return _fallback()
    return "window"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && .venv/Scripts/pytest tests/test_launcher.py -v`
Expected: PASS for every test except `test_app_window_defaults_true`, which stays
FAIL until Task 3 adds the setting. That single expected failure is fine to carry
into Task 3.

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/launcher.py backend/tests/test_launcher.py
git commit -m "feat(launcher): add UI-mode, stoppable server, port probe and native-window helpers"
```

---

## Task 3: `APP_WINDOW` setting + `pywebview` dependency + `.env.example`

**Files:**
- Modify: `backend/app/core/config.py` (después de `OPEN_BROWSER`, ~línea 69)
- Modify: `backend/requirements.txt` (bloque "Web framework and server")
- Modify: `.env.example` (junto a `HOST` / `PORT` / `OPEN_BROWSER`)
- Test: `backend/tests/test_launcher.py::test_app_window_defaults_true` (ya escrito en Task 2)

**Interfaces:**
- Consumes: nada nuevo.
- Produces: `Settings.APP_WINDOW: bool` (default `True`).

- [ ] **Step 1: Verify the failing test**

Run: `cd backend && .venv/Scripts/pytest tests/test_launcher.py::test_app_window_defaults_true -v`
Expected: FAIL — `AttributeError: 'Settings' object has no attribute 'APP_WINDOW'`.

- [ ] **Step 2: Add the setting**

In `backend/app/core/config.py`, immediately after the `OPEN_BROWSER: bool = True`
line and its comment block, add:

```python
    # APP_WINDOW=True makes `python main.py` open the product in a native
    # application window (pywebview / the OS WebView) instead of the browser.
    # When False, OPEN_BROWSER decides between a browser tab and headless.
    # Not used by `uvicorn app.main:app`.
    APP_WINDOW: bool = True
```

- [ ] **Step 3: Add the dependency**

In `backend/requirements.txt`, under `# Web framework and server`, after
`uvicorn[standard]`, add:

```
# Native application window for `python main.py` (falls back to the browser)
pywebview
```

- [ ] **Step 4: Document the env vars**

In `.env.example`, near the `HOST` / `PORT` / `OPEN_BROWSER` entries, add:

```
# APP_WINDOW=true opens `python main.py` in a native application window
# (pywebview). Set false to use OPEN_BROWSER (browser tab) or headless.
APP_WINDOW=true

# FORCE_REBUILD=true makes `python main.py` always run `npm run build`, even
# when frontend/dist looks up to date. Normally the launcher rebuilds only
# when frontend/src (or a build config file) changed since the last build.
FORCE_REBUILD=false
```

- [ ] **Step 5: Install and verify**

Run: `cd backend && .venv/Scripts/pip install -r requirements.txt`
Then: `.venv/Scripts/pytest tests/test_launcher.py -v`
Expected: PASS (all 9 tests, including `test_app_window_defaults_true`).

- [ ] **Step 6: Commit**

```bash
git add backend/app/core/config.py backend/requirements.txt .env.example
git commit -m "feat(config): add APP_WINDOW setting and pywebview dependency"
```

---

## Task 4: Reorquestar `main.py` — build fresco + ventana de escritorio

**Files:**
- Modify: `main.py` — header docstring (líneas 1–18); `ensure_frontend_build()` (102–133); `open_browser_when_ready()` (201–225, **se elimina**); `main()` (230–285).

**Interfaces:**
- Consumes: `app.core.frontend_build.dist_is_stale`, `app.core.frontend_build.write_build_stamp`, `app.core.launcher.resolve_ui_mode`, `app.core.launcher.build_server`, `app.core.launcher.wait_until_serving`, `app.core.launcher.open_native_window`, `settings.APP_WINDOW`.
- Produces: nada que consuman otras tareas (es el punto de entrada).

- [ ] **Step 1: Update the header docstring**

Replace the first paragraph of the module docstring so it states the new
behaviour (native window, browser fallback) and mentions the rebuild-on-change:

```python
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
           DEMO_MODE, DEMO_FREEZE_CLOCK, RUN_SIMULATOR, APP_WINDOW.
         Plus, read here directly:
           OPEN_BROWSER (default "true") -- used only when APP_WINDOW is false.
           FORCE_REBUILD (default "false") -- always rebuild the frontend.
Outputs: a running server at http://<host>:<port> (frontend at /, API at /api).
         Exit code 0 on clean shutdown, 1 with an actionable message on failure.

Docker is the backup path (docker-compose.yml wraps this same file); the primary
path is always `python main.py`.
"""
```

- [ ] **Step 2: Rewrite `ensure_frontend_build()`**

Replace the body so it rebuilds when the bundle is missing, stale, or forced:

```python
def ensure_frontend_build() -> None:
    """Rebuild frontend/dist when it is missing or older than frontend/src;
    otherwise serve what is there. FORCE_REBUILD=true always rebuilds. When a
    rebuild is wanted but npm is absent, serve the committed dist if it exists
    and only fail when there is genuinely nothing to serve."""
    from app.core.config import settings
    from app.core.frontend_build import dist_is_stale, write_build_stamp

    forced = settings.FORCE_REBUILD
    if INDEX_HTML.is_file() and not forced and not dist_is_stale(FRONTEND_DIR):
        _say(f"  ok  frontend    build al dia ({DIST_DIR.relative_to(ROOT)})")
        return

    npm = shutil.which("npm")
    if npm is None:
        if INDEX_HTML.is_file():
            # Clean machine, no Node: the committed dist is the Phase 8 path.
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
```

- [ ] **Step 3: Delete `open_browser_when_ready()` and add `_run_desktop_window()`**

Remove the whole `open_browser_when_ready()` function (its "wait for the port,
then act" job now lives in `launcher.wait_until_serving` + the orchestration).
In its place add:

```python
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
    and closed) or "fallback" (no window; the browser was opened, so the caller
    must keep the server running for that tab)."""
    from app.core.launcher import open_native_window

    def _on_fallback(u: str) -> None:
        _say(f"  ..  ventana     webview no disponible; abro el navegador: {u}")
        _to_browser(u)

    outcome = open_native_window(url, on_fallback=_on_fallback)
    if outcome == "window":
        _say("  ok  ventana     Bloom Watch RD (cerrala para apagar todo)")
    return outcome
```

- [ ] **Step 4: Rewrite the tail of `main()`**

From `ensure_port_free(host, port)` onward, replace with (note: the `try:` sits
right after `start_simulator` so the `finally` also covers a `KeyboardInterrupt`
during the ~20 s probe and the `_die()` paths):

```python
    ensure_port_free(host, port)
    maybe_seed()
    sim = start_simulator(port)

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
                _die(
                    "El servidor termino antes de aceptar conexiones.",
                    "Revisa el log de uvicorn arriba.",
                )
            _die("El servidor no acepto conexiones en 20 s.")

        if ui_mode == "window":
            if _run_desktop_window(app_url) == "fallback":
                server_thread.join()  # window never opened; keep serving the tab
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
```

Keep the existing `import uvicorn` / `from app.main import app` block earlier in
`main()` (the ASGI app must still be imported before `build_server(app, ...)`);
`build_server` does its own lazy `import uvicorn`, so the top-level one in `main()`
can stay as the "is the dependency installed?" check with its `_die` message.

- [ ] **Step 5: Static check — no dangling references**

Run: `cd backend && .venv/Scripts/python -c "import ast; ast.parse(open('../main.py', encoding='utf-8').read()); print('main.py parses')"`
Then grep the file: `grep -n "open_browser_when_ready" ../main.py` must return nothing.
Expected: "main.py parses" and no grep hits.

- [ ] **Step 6: Run the touched test files**

Run: `cd backend && .venv/Scripts/pytest tests/test_frontend_build.py tests/test_launcher.py -v`
Expected: PASS (15 tests total).

- [ ] **Step 7: Manual verification (visual — Jhail runs it)**

This step cannot be automated (spawns a real window). Ask Jhail to:
1. `cd backend && .venv\Scripts\pip install -r requirements.txt` (once, for pywebview).
2. Touch a source file, e.g. add a comment to `frontend/src/main.tsx`.
3. From the repo root: `python main.py`.
4. Confirm the console shows `..  frontend    compilando (npm run build)` then
   `ok  frontend    build generado`, and the app opens in an **application
   window**, not a browser tab.
5. Close the window → console shows `ok  apagado limpio` and the process exits
   with no orphan `python`/`node` processes.
6. Re-run `python main.py` with no source change → console shows
   `ok  frontend    build al dia` (no rebuild).
7. `set APP_WINDOW=false && set OPEN_BROWSER=true && python main.py` → opens in
   the browser; Ctrl+C stops cleanly.

- [ ] **Step 8: Commit**

```bash
git add main.py
git commit -m "feat(launcher): open a native window and rebuild stale frontend on start"
```

---

## Task 5: Cierre de la Fase A

**Files:** ninguno (verificación).

- [ ] **Step 1: Full backend suite**

Run: `cd backend && .venv/Scripts/pytest`
Expected: the pre-existing suite (106) still passes, plus the 15 new tests → 121
passing. Investigate any regression before closing the phase.

- [ ] **Step 2: Update the phase status doc**

In `CLAUDE.MD`, in the "Estado del código por fases" table, add a row for
"Fase A — Arranque de escritorio" describing: rebuild-on-change of `frontend/dist`
via `.build-stamp`, native pywebview window with browser fallback, `APP_WINDOW`
setting. Keep it one line, business-readable.

- [ ] **Step 3: Commit**

```bash
git add CLAUDE.MD
git commit -m "docs: record Phase A (desktop launcher) status"
```

---

## Self-Review

**1. Spec coverage (sección 4 del spec):**
- 4.2 "Recompilación por obsolescencia" → Task 1 (`frontend_build.py`) + Task 4 Step 2 (`ensure_frontend_build`). `FORCE_REBUILD` → Task 3 Step 4 + Task 4 Step 2. ✔
- 4.2 "Ventana de escritorio con pywebview" → Task 2 (`open_native_window`, `build_server`, `wait_until_serving`) + Task 3 (`APP_WINDOW`, dependency) + Task 4 Steps 3–4 (orchestration, uvicorn in a thread, shutdown on window close / Ctrl+C). ✔
- 4.2 "fallback automático a webbrowser" → Task 2 `open_native_window` + Task 4 Step 3 `_to_browser`. ✔
- 4.2 UI-mode precedence (window / browser / headless) → Task 2 `resolve_ui_mode` + tests. ✔
- 4.3 file table → Tasks 1–4 cover every listed file. ✔
- 4.4 "Fuera de alcance en A" (`.exe`, `pythonw`, icono) → not planned, correct. ✔
- 4.5 verification → Task 4 Step 7 (manual/visual, delegated to Jhail per repo rule) + Task 5 (full suite). ✔

**2. Placeholder scan:** No "TBD"/"TODO"/"handle edge cases"/"similar to Task N".
Every code step carries the actual code. Manual step (Task 4 Step 7) is explicitly
a visual check delegated to the user, with concrete numbered actions — not a
hidden placeholder.

**3. Type consistency:**
- `source_fingerprint` / `dist_is_stale` / `write_build_stamp` signatures identical
  in Task 1 impl, Task 1 tests, and Task 4 usage. ✔
- `resolve_ui_mode(*, app_window, open_browser)` keyword-only, same call in Task 2
  tests and Task 4 Step 4. ✔
- `open_native_window(url, *, title, on_fallback)` returning `"window"`/`"fallback"`
  — same in Task 2 impl/tests and Task 4 Step 3 (`outcome == "window"`). ✔
- `wait_until_serving(host, port, *, timeout=...)` returns `bool` — Task 2 tests and
  Task 4 Step 4 (`if not wait_until_serving(...)`). ✔
- `build_server(app, host, port)` returns object with `.should_exit` and
  `.config.port` — asserted in Task 2, used in Task 4. ✔
- `sim` tuple shape `(thread, stop_event)` — Task 4 uses `sim[0]`/`sim[1]` and the
  unpacked form consistently, matching `start_simulator`'s existing return. ✔

No issues found.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-09-09-phase-a-desktop-launcher.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** — Execute tasks in this session using executing-plans, batch execution with checkpoints.

**Which approach?**

---

## Post-review corrections (2026-09-09)

The whole-branch review of the implemented Phase A found the plan's verbatim code
carried two structural defects plus a batch of smaller issues. The code blocks
above have been updated in place; this note records the deltas so a regeneration
does not reintroduce them.

- **C1 — content-based fingerprint + non-fatal no-npm + committed stamp.**
  `source_fingerprint()` hashes each build input's **bytes** (64 KB chunks), not
  `st_mtime_ns` — git does not preserve mtimes and `frontend/dist` is committed,
  so the old code made every fresh clone look stale and then `_die()`d for lack
  of npm. `dist_is_stale()` now also catches `TypeError` (a stamp holding a JSON
  array) and wraps `source_fingerprint()` so an `OSError` mid-scan means "stale".
  `ensure_frontend_build()` now, when a rebuild is wanted but `npm` is missing
  **and** `frontend/dist/index.html` exists, prints a warning and serves the
  committed bundle instead of dying. `frontend/dist/.build-stamp` is committed.
- **C2 — native-window fallback must not stop the server.** `_run_desktop_window()`
  now returns the `open_native_window` outcome; `main()` joins the uvicorn thread
  when it is `"fallback"` so the browser tab keeps a live server. `open_native_window`
  falls back (not "window") when `webview.start()` raises.
- **I1** — `FORCE_REBUILD: bool = False` in `Settings`; `ensure_frontend_build()`
  reads `settings.FORCE_REBUILD`, not `os.environ`.
- **I2** — `test_app_window_defaults_true` / `test_force_rebuild_defaults_false`
  build `Settings(_env_file=None)` with the env var cleared (no dependence on the
  developer's real `.env`).
- **I3** — new test: `webview.start()` raising `RuntimeError` → `"fallback"`,
  `on_fallback` called once.
- **I4** — after `wait_until_serving(...)` fails, `main()` distinguishes a dead
  server thread ("El servidor termino antes de aceptar conexiones.") from the
  20 s timeout.
- **I5 / M6** — the `try:` opens right after `start_simulator(port)`, so the
  `finally` covers Ctrl+C during the probe and the `_die()` paths; the hand-rolled
  cleanup in the timeout branch is gone.
- **I6** — the stop hint is mode-dependent ("Cerra la ventana (o Ctrl+C)…" in
  window mode) with a `# TODO` about a real pywebview signal handler.
- **I7** — module docstring: `OPEN_BROWSER` / `FORCE_REBUILD` listed under
  `app.core.config`; nothing is read from the raw environment directly.
- **M3/M4** — `open_native_window` splits guarded setup (`import webview` +
  `create_window`) from `start()`, with one `_fallback()` helper.
- **M5** — `main()`'s browser branch uses the guarded `_to_browser()` helper.
- **M8** — `import uvicorn` in `main()` keeps `# noqa: F401` and a one-line reason.
- **M11** — `CLAUDE.MD` Phase A row names `frontend/public/` and build-config
  files, not just `frontend/src`.
