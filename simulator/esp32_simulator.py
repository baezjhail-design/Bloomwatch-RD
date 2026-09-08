#!/usr/bin/env python3
"""
Purpose: Simulate N ESP32 field devices POSTing telemetry to the backend, with
         realistic drift, occasional signal loss and a discharging battery. Use
         it for demos and for exercising the ingestion path. Standard library
         only - no install, runs with any Python 3.9+.
Inputs:  CLI flags: --devices, --interval, --rounds, --url, --key, --zonas, --seed.
         Or, in-process: start_in_thread(...) for the `python main.py` launcher.
Outputs: HTTP POSTs to {url}/api/telemetry; one status line per attempt on stdout.

Example:
    python esp32_simulator.py --devices 6 --interval 5
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

DEFAULT_URL = "http://127.0.0.1:8000"
DEFAULT_KEY = "demo-device-key-001"
DEFAULT_ZONAS = "A1,B2,C3,D4,E1,F2,A3,B4"


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _wait(stop_event: threading.Event | None, seconds: float) -> bool:
    """Sleep `seconds`, but wake immediately if asked to stop. Returns True when
    a stop was requested."""
    if stop_event is not None:
        return stop_event.wait(seconds)
    time.sleep(seconds)
    return False


class SimulatedDevice:
    """One ESP32 with soil-moisture, temperature, battery and signal state."""

    def __init__(self, device_id: str, zona_codigo: str, rng: random.Random) -> None:
        self.device_id = device_id
        self.zona_codigo = zona_codigo
        self._rng = rng
        self.humedad = rng.uniform(28.0, 46.0)
        self.bateria = rng.uniform(80.0, 100.0)
        self.rssi = rng.randint(-72, -52)
        self._signal_down_rounds = 0

    def advance(self) -> None:
        # Soil moisture: random walk, gently pulled back toward ~36 %.
        drift = self._rng.gauss(0.0, 0.9)
        pull = (36.0 - self.humedad) * 0.02
        self.humedad = _clamp(self.humedad + drift + pull, 6.0, 62.0)

        # Battery: monotonic drain with jitter.
        self.bateria = max(0.0, self.bateria - self._rng.uniform(0.03, 0.12))

        # Signal: usually fine, occasionally drops for a few rounds.
        if self._signal_down_rounds > 0:
            self._signal_down_rounds -= 1
        elif self._rng.random() < 0.04:
            self._signal_down_rounds = self._rng.randint(1, 4)
        self.rssi = self._rng.randint(-95, -48)

    @property
    def signal_ok(self) -> bool:
        return self._signal_down_rounds == 0

    def _temperatura(self, now: datetime) -> float:
        hour = now.hour + now.minute / 60.0
        diurnal = math.sin(2 * math.pi * (hour - 9) / 24.0)
        return round(26.0 + 4.0 * diurnal + self._rng.gauss(0.0, 0.4), 1)

    def payload(self, now: datetime) -> dict:
        return {
            "device_id": self.device_id,
            "zona_codigo": self.zona_codigo,
            "timestamp": now.isoformat(),
            "humedad_suelo_pct": round(self.humedad, 1),
            "temperatura_c": self._temperatura(now),
            "bateria_pct": round(self.bateria, 1),
            "rssi": self.rssi,
        }


def _post(endpoint: str, key: str, payload: dict, timeout: float = 10.0):
    request = urllib.request.Request(
        endpoint, data=json.dumps(payload).encode("utf-8"), method="POST"
    )
    request.add_header("Content-Type", "application/json")
    request.add_header("X-Device-Key", key)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def _build_devices(count: int, zonas: list[str], seed: int) -> list[SimulatedDevice]:
    return [
        SimulatedDevice(
            f"esp32-{i:02d}", zonas[i % len(zonas)], random.Random(seed + i)
        )
        for i in range(count)
    ]


def run(args: argparse.Namespace, stop_event: threading.Event | None = None) -> int:
    zonas = [z.strip() for z in args.zonas.split(",") if z.strip()]
    devices = _build_devices(args.devices, zonas, args.seed)
    endpoint = args.url.rstrip("/") + "/api/telemetry"

    print(
        f"simulating {len(devices)} devices -> {endpoint} "
        f"every {args.interval}s (Ctrl+C to stop)"
    )

    # Give an embedding launcher a moment to get uvicorn listening.
    warmup = getattr(args, "warmup", 0.0)
    if warmup and _wait(stop_event, warmup):
        return 0

    sent = failed = skipped = 0
    round_no = 0
    try:
        while args.rounds == 0 or round_no < args.rounds:
            if stop_event is not None and stop_event.is_set():
                break
            round_no += 1
            now = datetime.now(timezone.utc)
            for device in devices:
                device.advance()
                if not device.signal_ok:
                    skipped += 1
                    print(
                        f"[r{round_no}] {device.device_id} {device.zona_codigo}  "
                        f"SKIP (signal down)  bat={device.bateria:.0f}%"
                    )
                    continue
                try:
                    status, body = _post(endpoint, args.key, device.payload(now))
                    sent += 1
                    print(
                        f"[r{round_no}] {device.device_id} {device.zona_codigo}  "
                        f"{status}  bat={device.bateria:.0f}%  rssi={device.rssi}  "
                        f"next={body.get('next_poll_seconds')}s"
                    )
                except urllib.error.HTTPError as exc:
                    failed += 1
                    print(
                        f"[r{round_no}] {device.device_id} {device.zona_codigo}  "
                        f"HTTP {exc.code}  {exc.read().decode('utf-8')[:120]}"
                    )
                except urllib.error.URLError as exc:
                    failed += 1
                    print(
                        f"[r{round_no}] {device.device_id} {device.zona_codigo}  "
                        f"ERROR  {exc.reason}"
                    )
            if args.rounds == 0 or round_no < args.rounds:
                if _wait(stop_event, args.interval):
                    break
    except KeyboardInterrupt:
        print("\ninterrupted")

    print(f"done. rounds={round_no} sent={sent} skipped={skipped} failed={failed}")
    return 1 if failed and not sent else 0


def start_in_thread(
    *,
    devices: int = 6,
    interval: float = 5.0,
    url: str = DEFAULT_URL,
    key: str = DEFAULT_KEY,
    zonas: str = DEFAULT_ZONAS,
    seed: int = 42,
    warmup: float = 2.0,
) -> tuple[threading.Thread, threading.Event]:
    """Run the simulator forever in a daemon thread. Returns (thread, stop_event);
    call stop_event.set() for a clean stop. Used by the `python main.py` launcher
    so the demo has live telemetry without a second terminal."""
    args = argparse.Namespace(
        devices=devices,
        interval=interval,
        rounds=0,
        url=url,
        key=key,
        zonas=zonas,
        seed=seed,
        warmup=warmup,
    )
    stop_event = threading.Event()
    thread = threading.Thread(
        target=run, args=(args, stop_event), name="esp32-simulator", daemon=True
    )
    thread.start()
    return thread, stop_event


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ESP32 telemetry simulator")
    parser.add_argument("--devices", type=int, default=6, help="number of devices")
    parser.add_argument(
        "--interval", type=float, default=5.0, help="seconds between rounds"
    )
    parser.add_argument(
        "--rounds", type=int, default=0, help="number of rounds (0 = run forever)"
    )
    parser.add_argument("--url", default=DEFAULT_URL, help="backend base URL")
    parser.add_argument("--key", default=DEFAULT_KEY, help="X-Device-Key value")
    parser.add_argument(
        "--zonas", default=DEFAULT_ZONAS, help="comma-separated zona codes to use"
    )
    parser.add_argument("--seed", type=int, default=42, help="RNG seed")
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
