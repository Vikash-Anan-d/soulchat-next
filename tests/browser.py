"""Run a disposable browser walkthrough from the project root."""

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright


def test_ui(p, base):
    browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
    page = browser.new_page(viewport={"width": 1366, "height": 900})
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    def find(role, name):
        return page.get_by_role(role, name=name, exact=True).first

    def btn(name):
        find("button", name).click()

    def link(name):
        if not find("link", name).is_visible() and page.locator("#menu").is_visible():
            page.locator("#menu").click()
        find("link", name).click()

    def fill(name, value):
        page.locator(f'[name="{name}"]').fill(value)

    def shot(name):
        page.evaluate("document.querySelector('#status').textContent=''")
        page.wait_for_timeout(380)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.screenshot(path=f"docs/{name}.png", full_page=True)
        result = Axe().run(page)
        if result.violations_count:
            print(result.generate_report())
        assert not result.violations_count

    page.goto(base)
    find("link", "Begin your journey →").wait_for()
    shot("landing")
    link("Get started")
    fill("display_name", "Mira")

    def credentials():
        fill("email", "mira@example.com")
        fill("password", "walking-among-roses")

    credentials()
    btn("Create account")
    assert page.locator('[name="adult"]:invalid').count() == 1
    page.check('[name="adult"]')
    btn("Create account")
    page.locator("code").wait_for()
    link("Sign in")
    credentials()
    btn("Sign in")
    fill("interests", "music, books")
    fill("goals", "Read more")
    page.check('[name="consent"]')
    btn("Save preferences")
    today = date.fromisoformat(page.locator('[name="day"]').input_value())
    for i, mood in enumerate(["okay", "good", "low", "great", "good"]):
        if i:
            link("Daily check-in")
        fill("day", (today - timedelta(days=4 - i)).isoformat())
        page.select_option('[name="mood"]', mood)
        page.select_option('[name="energy"]', str([3, 4, 2, 5, 4][i]))
        fill("activity", "Reading" if i % 2 else "Walk")
        btn("Save check-in")
        find("heading", "Insights").wait_for()
    find("heading", "Latest five dates").wait_for()
    shot("insights")
    link("Overview")
    find("heading", "Hello, Mira").wait_for()
    shot("dashboard")
    page.set_viewport_size({"width": 768, "height": 960})
    link("Journal")
    fill("body", "<b>kept as text</b>")
    btn("Save entry")
    page.get_by_text("<b>kept as text</b>", exact=True).wait_for()
    shot("journal")
    page.set_viewport_size({"width": 375, "height": 812})
    btn("Switch color theme")
    link("SoulChat")
    fill("body", "I feel overwhelmed")
    btn("Send")
    page.locator(".other").wait_for()
    shot("mobile")
    link("Communities")
    btn("Join")
    link("Discussion")
    fill("body", "A new chapter")
    btn("Post")
    page.get_by_text("A new chapter").wait_for()
    btn("Sign out")
    find("link", "Get started").wait_for()
    assert not errors, errors
    browser.close()
    print("Browser walkthrough passed")


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        env = dict(
            os.environ,
            DATABASE_URL="sqlite:///" + str(Path(tmp) / "test.db"),
            APP_ENV="test",
            SOCIAL_ENABLED="1",
            ORIGIN="",
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True
        )
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            env=env,
        )
        try:
            for _ in range(80):
                try:
                    urllib.request.urlopen(base + "/api/ready", timeout=0.3).close()
                    break
                except OSError:
                    time.sleep(0.15)
            with sync_playwright() as p:
                test_ui(p, base)
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    main()
