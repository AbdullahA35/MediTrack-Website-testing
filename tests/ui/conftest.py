"""Browser and isolated Flask server fixtures for Selenium UI tests."""

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from tests.ui.pages import LoginPage


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def pytest_addoption(parser):
    """Register options used by the Selenium browser fixture."""
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Run Selenium tests with a visible browser instead of headless Chrome.",
    )


@pytest.fixture
def app_server(tmp_path, request):
    """Start a fresh app process backed by a per-test temporary SQLite file."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    base_url = f"http://127.0.0.1:{port}"
    database_path = tmp_path / "ui_test.sqlite3"
    log_path = tmp_path / "flask-server.log"
    server_log = log_path.open("w", encoding="utf-8")
    env = os.environ.copy()
    env["MEDITRACK_DATABASE_URI"] = f"sqlite:///{database_path.as_posix()}"
    env["MEDITRACK_SECRET_KEY"] = "isolated-selenium-test-secret"
    env["MEDITRACK_UI_TEST_MODE"] = "1"

    process = subprocess.Popen(
        [sys.executable, "-m", "tests.ui.server", str(port)],
        cwd=PROJECT_ROOT,
        env=env,
        stdout=server_log,
        stderr=subprocess.STDOUT,
    )

    try:
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            if process.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"{base_url}/login", timeout=1) as response:
                    if response.status == 200:
                        break
            except (OSError, urllib.error.URLError):
                time.sleep(0.2)
        else:
            raise RuntimeError("The isolated Flask UI server did not become ready within 25 seconds.")

        if process.poll() is not None:
            raise RuntimeError(f"The isolated Flask UI server exited early (code {process.returncode}).")
        yield base_url
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        server_log.close()
        report = getattr(request.node, "rep_call", None)
        if report and report.failed and log_path.exists():
            diagnostic_dir = PROJECT_ROOT / "test-results" / "ui"
            diagnostic_dir.mkdir(parents=True, exist_ok=True)
            safe_name = request.node.name.replace("/", "_").replace("\\", "_")
            shutil.copy2(log_path, diagnostic_dir / f"{safe_name}-server.log")


@pytest.fixture
def browser(request, app_server):
    """Create one isolated Chrome session and save diagnostics on test failure."""
    options = Options()
    if not request.config.getoption("--headed"):
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,1100")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    if os.name != "nt":
        options.add_argument("--no-sandbox")
    chrome_binary = os.environ.get("CHROME_BINARY")
    if chrome_binary:
        options.binary_location = chrome_binary

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(20)
    driver.implicitly_wait(0)
    yield driver
    try:
        report = getattr(request.node, "rep_call", None)
        if report and report.failed:
            diagnostic_dir = PROJECT_ROOT / "test-results" / "ui"
            diagnostic_dir.mkdir(parents=True, exist_ok=True)
            safe_name = request.node.name.replace("/", "_").replace("\\", "_")
            driver.save_screenshot(str(diagnostic_dir / f"{safe_name}.png"))
            (diagnostic_dir / f"{safe_name}.html").write_text(driver.page_source, encoding="utf-8")
            (diagnostic_dir / f"{safe_name}.url.txt").write_text(driver.current_url, encoding="utf-8")
    except Exception as error:  # diagnostics must not prevent browser cleanup
        print(f"Could not save Selenium failure diagnostics: {error}", file=sys.stderr)
    finally:
        driver.quit()


@pytest.fixture
def logged_in(browser, app_server):
    """Log into the isolated UI server as the default seeded test user."""
    return LoginPage(browser, app_server).open().login("ui_test_user", "UiTestPass123")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        item.rep_call = report
