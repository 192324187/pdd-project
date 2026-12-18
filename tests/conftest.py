"""Shared QA fixtures, live test servers, Chrome WebDriver builders, and Excel result synchronization."""

from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from typing import Iterator

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "ai-smart-vision-backend"
FRONTEND_DIR = ROOT / "ai-smart-vision-frontend"

# Set test environment overrides before any backend module is imported at collection time
os.environ["CORS_ORIGINS"] = "*"
_qa_yolo_dir = BACKEND_DIR / ".local_data" / "ultralytics"
_qa_yolo_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(_qa_yolo_dir))

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import qa_excel_updater  # noqa: E402

_CASE_STATUSES: dict[str, str] = {}
_FAILURES: dict[str, str] = {}
_CASE_LOCK = threading.Lock()


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "case_ids(*ids): Map pytest case to Excel Test IDs.")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    if report.failed:
        with _CASE_LOCK:
            _FAILURES[item.nodeid] = str(report.longrepr)[-700:]
    if report.when != "call":
        return
    marker = item.get_closest_marker("case_ids")
    if not marker:
        return
    status = "Passed" if report.passed else ("Skipped" if report.skipped else "Failed")
    with _CASE_LOCK:
        for cid in marker.args:
            prev = _CASE_STATUSES.get(cid)
            if prev == "Failed" or status == "Failed":
                _CASE_STATUSES[cid] = "Failed"
            elif status == "Passed":
                _CASE_STATUSES[cid] = "Passed"
            elif prev is None:
                _CASE_STATUSES[cid] = status


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for node, msg in _FAILURES.items():
            clean_msg = " | ".join(line.strip() for line in msg.splitlines() if line.strip())[:500]
            sys.__stdout__.write(f"::error title={node}::{clean_msg}\n")
        if exitstatus != 0 and not _FAILURES:
            sys.__stdout__.write(f"::error title=pytest_exit::pytest exited with status {exitstatus} before test call\n")
        sys.__stdout__.flush()
    if not _CASE_STATUSES:
        return
    out_json = ROOT / "tests" / "qa_execution_results.json"
    payload = {
        "exitstatus": exitstatus,
        "executed_count": len(_CASE_STATUSES),
        "passed_count": sum(1 for v in _CASE_STATUSES.values() if v == "Passed"),
        "failed_count": sum(1 for v in _CASE_STATUSES.values() if v == "Failed"),
        "failures": _FAILURES,
        "case_statuses": dict(sorted(_CASE_STATUSES.items())),
    }
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    summary = qa_excel_updater.apply_execution_results(_CASE_STATUSES)
    print(f"\n[QA] Synced {len(_CASE_STATUSES)} executed cases into 5 Excel workbooks -> {summary}")


def _port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex((host, port)) == 0


def _wait_http(url: str, timeout: float = 15.0) -> None:
    import urllib.request

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


@pytest.fixture(scope="session")
def backend_url() -> Iterator[str]:
    """Ensure local FastAPI test backend runs on 127.0.0.1:8000 in its own clean subprocess."""
    base = "http://127.0.0.1:8000"
    if _port_open("127.0.0.1", 8000):
        yield base
        return

    server_log = Path(tempfile.gettempdir()) / "smart_vision_qa_server.err.log"
    err_fp = open(server_log, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "tests" / "qa_server.py")],
        cwd=BACKEND_DIR,
        stdout=subprocess.DEVNULL,
        stderr=err_fp,
    )
    try:
        try:
            _wait_http(f"{base}/api/health", timeout=20.0)
        except Exception as exc:
            err_fp.flush()
            tail = server_log.read_text(encoding="utf-8", errors="replace")[-400:] if server_log.exists() else ""
            if os.environ.get("GITHUB_ACTIONS") == "true":
                sys.__stdout__.write(f"::error title=qa_server_startup::{exc} | {tail!r}\n")
                sys.__stdout__.flush()
            raise
        yield base
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()
        err_fp.close()
        try:
            server_log.unlink(missing_ok=True)
        except OSError:
            pass


@pytest.fixture(scope="session")
def frontend_url(backend_url: str) -> Iterator[str]:
    """Serve built Vite dist/ preview on 127.0.0.1:4175 for headless Chrome Selenium & Mobile suites."""
    port = 4175
    base = f"http://127.0.0.1:{port}"
    dist_index = FRONTEND_DIR / "dist" / "index.html"
    if not dist_index.is_file():
        subprocess.run(["npm", "run", "build"], cwd=FRONTEND_DIR, check=True, shell=(os.name == "nt"))

    vite_cmd = ["npx", "--no-install", "vite", "preview", "--host", "127.0.0.1", "--port", str(port)]
    proc = subprocess.Popen(
        vite_cmd,
        cwd=FRONTEND_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        shell=(os.name == "nt"),
    )
    try:
        _wait_http(base, timeout=20.0)
        yield base
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()


def build_chrome_driver(width: int = 1280, height: int = 800, mobile: bool = False, deny_camera: bool = False) -> webdriver.Chrome:
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument(f"--window-size={width},{height}")
    if deny_camera:
        opts.add_argument("--deny-permission-prompts")
        opts.add_experimental_option("prefs", {"profile.default_content_setting_values.media_stream_camera": 2})
    else:
        opts.add_argument("--use-fake-device-for-media-stream")
        opts.add_argument("--use-fake-ui-for-media-stream")
    if mobile:
        opts.add_experimental_option(
            "mobileEmulation",
            {
                "deviceMetrics": {"width": width, "height": height, "pixelRatio": 2.0, "touch": True},
                "userAgent": (
                    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
                ),
            },
        )
    opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    from selenium.webdriver.chrome.service import Service as ChromeService

    cache_root = Path.home() / ".cache" / "selenium" / "chromedriver"
    cached_drivers = sorted(cache_root.rglob("chromedriver.exe" if os.name == "nt" else "chromedriver")) if cache_root.exists() else []
    win_chrome = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if os.name == "nt" and win_chrome.is_file():
        opts.binary_location = str(win_chrome)
    if cached_drivers:
        driver = webdriver.Chrome(service=ChromeService(executable_path=str(cached_drivers[-1])), options=opts)
    else:
        driver = webdriver.Chrome(options=opts)
    driver.set_page_load_timeout(20)
    return driver


def scroll_and_click(driver: webdriver.Chrome, element) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    element.click()


@pytest.fixture(scope="session")
def desktop_driver(frontend_url: str) -> Iterator[webdriver.Chrome]:
    driver = build_chrome_driver(1280, 800, mobile=False)
    try:
        yield driver
    finally:
        driver.quit()


@pytest.fixture(scope="session")
def mobile_driver(frontend_url: str) -> Iterator[webdriver.Chrome]:
    driver = build_chrome_driver(390, 844, mobile=True)
    try:
        yield driver
    finally:
        driver.quit()


def install_speech_spy(driver: webdriver.Chrome) -> None:
    driver.execute_script(
        """
        window.__qaSpoken = [];
        if (window.speechSynthesis) {
            window.speechSynthesis.cancel = function(){ window.__qaSpeechCancelled = true; };
            window.speechSynthesis.pause = function(){ window.__qaSpeechPaused = true; };
            window.speechSynthesis.resume = function(){ window.__qaSpeechResumed = true; };
            window.speechSynthesis.getVoices = function(){ return []; };
            window.speechSynthesis.speak = function(u){ window.__qaSpoken.push({text: u.text, lang: u.lang, volume: u.volume, rate: u.rate}); };
        }
        """
    )


def set_authenticated_session(driver: webdriver.Chrome, frontend_url: str, onboarded: bool = True) -> None:
    driver.get(f"{frontend_url}/")
    WebDriverWait(driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
    driver.execute_script(
        """
        localStorage.clear();
        localStorage.setItem('smartVisionToken', 'qa-valid-token');
        localStorage.setItem('smartVisionRefreshToken', 'qa-refresh-token');
        localStorage.setItem('smartVisionUid', 'qa-user-1');
        localStorage.setItem('smartVisionEmail', 'qa@smartvision.app');
        localStorage.setItem('smartVisionName', 'Lakshmi');
        if (arguments[0]) {
            localStorage.setItem('smartVisionOnboarded_qa-user-1', 'true');
        }
        """,
        onboarded,
    )
