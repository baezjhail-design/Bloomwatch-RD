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

    Returns:
      "window"   - a native window was created and shown (and has since been
                   closed by the user).
      "fallback" - pywebview is not installed, or the platform webview could not
                   start (no WebView2 runtime, no display). `on_fallback(url)` is
                   called first when given. The caller must keep the server alive
                   in this case (spec 4.2: "el servidor sigue vivo").

    `import webview` and `create_window` are the guarded setup: a failure there
    means no window ever appeared, so we fall back. `start()` is called after;
    a failure from `start()` also falls back, because pywebview raises out of
    `start()` when the webview backend never comes up -- the common
    WebView2-missing case -- and stopping the server then would strand the demo.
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
