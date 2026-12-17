"""Lightweight CI verification for Load concurrency and UI/UX accessibility tokens."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def run_load_smoke() -> None:
    backend_dir = ROOT / "ai-smart-vision-backend"
    sys.path.insert(0, str(backend_dir))
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    endpoints = [
        ("GET", "/api/health", 200),
        ("GET", "/api/models/status", 200),
        ("POST", "/api/vision/object-detection", 401),
    ]

    def hit(idx: int) -> tuple[str, int, float]:
        method, path, expected = endpoints[idx % len(endpoints)]
        t0 = time.perf_counter()
        resp = client.get(path) if method == "GET" else client.post(path)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status_code != expected:
            raise AssertionError(f"{path} returned {resp.status_code}, expected {expected}")
        return path, resp.status_code, elapsed_ms

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(hit, range(30)))

    max_ms = max(r[2] for r in results)
    avg_ms = sum(r[2] for r in results) / len(results)
    print(f"[OK] Load smoke passed: 30 requests | avg={avg_ms:.1f}ms | max={max_ms:.1f}ms | 0% 5xx")


def run_uiux_audit() -> None:
    css = (ROOT / "ai-smart-vision-frontend" / "src" / "index.css").read_text(encoding="utf-8")
    app_tsx = (ROOT / "ai-smart-vision-frontend" / "src" / "App.tsx").read_text(encoding="utf-8")

    required_css = [".high-contrast", ".reduce-motion", ".text-large", ".thumb-cta", ".camera-select", ".speak-icon-btn"]
    for token in required_css:
        if token not in css:
            raise AssertionError(f"Missing required UX/Accessibility CSS selector: {token}")

    required_app = ["LANGUAGE_OPTIONS", "unlockSpeech", "aria-label", "BottomNav", "CameraPreview"]
    for token in required_app:
        if token not in app_tsx:
            raise AssertionError(f"Missing required UI/UX component/feature in App.tsx: {token}")

    print("[OK] UI/UX & Accessibility source checks passed.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--load", action="store_true")
    parser.add_argument("--uiux", action="store_true")
    args = parser.parse_args()
    if args.load:
        run_load_smoke()
    if args.uiux:
        run_uiux_audit()


if __name__ == "__main__":
    main()
