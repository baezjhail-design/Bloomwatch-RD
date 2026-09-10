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


def test_app_window_defaults_true(monkeypatch):
    # Construct Settings with env-file loading disabled and the env var cleared
    # so the developer's real root .env cannot flip this default under the test.
    monkeypatch.delenv("APP_WINDOW", raising=False)
    assert Settings(_env_file=None).APP_WINDOW is True


def test_force_rebuild_defaults_false(monkeypatch):
    monkeypatch.delenv("FORCE_REBUILD", raising=False)
    assert Settings(_env_file=None).FORCE_REBUILD is False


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


def test_open_native_window_falls_back_when_start_raises(monkeypatch):
    # WebView2 runtime missing / no display: pywebview raises out of start().
    # The server must stay alive, so this falls back to the browser (spec 4.2).
    created = []

    def _start_boom():
        raise RuntimeError("no WebView2 runtime")

    fake = types.SimpleNamespace(
        create_window=lambda *a, **k: created.append((a, k)),
        start=_start_boom,
    )
    monkeypatch.setitem(sys.modules, "webview", fake)
    fell_back = []
    result = launcher.open_native_window(
        "http://localhost:8000", on_fallback=fell_back.append
    )
    assert result == "fallback"
    assert fell_back == ["http://localhost:8000"]  # on_fallback called exactly once
    assert len(created) == 1  # the window was set up before start() blew up
