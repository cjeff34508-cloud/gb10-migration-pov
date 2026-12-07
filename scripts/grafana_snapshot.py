"""Screenshot of the Atlas Grafana dashboard (step 5.2 evidence). Optional tool, not an Atlas dependency: runs from a
separate venv with Playwright (python -m venv ~/.cache/pw-venv; pip install playwright; playwright install
chromium-headless-shell). Logs in with the admin password from ~/.config/pov/secrets.env (never printed).

Usage: ~/.cache/pw-venv/bin/python scripts/grafana_snapshot.py OUT.png [--minutes 30]
"""

import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def secret(name: str) -> str:
    for line in (Path.home() / ".config" / "pov" / "secrets.env").read_text().splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1]
    raise SystemExit(f"{name} missing")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--minutes", type=int, default=30)
    a = ap.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1600, "height": 2000})
        page.goto("http://127.0.0.1:8703/login")
        page.fill("input[name=user]", "admin")
        page.fill("input[name=password]", secret("GRAFANA_ADMIN_PASSWORD"))
        page.click("button[type=submit]")
        page.wait_for_url("**/?orgId=1**", timeout=15000)
        page.goto(f"http://127.0.0.1:8703/d/atlas-pov?orgId=1&kiosk&from=now-{a.minutes}m&to=now&refresh=")
        page.wait_for_timeout(8000)  # panels query and render
        page.screenshot(path=a.out, full_page=True)
        b.close()
    print("saved", a.out, os.path.getsize(a.out), "bytes")


if __name__ == "__main__":
    main()
