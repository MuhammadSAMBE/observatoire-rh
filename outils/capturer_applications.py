"""Captures d'écran des applications Shiny et Streamlit pour le portfolio.

Lancer d'abord les applications (`make shiny` et `make streamlit`), puis :
    uv run python outils/capturer_applications.py
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CAPTURES = Path(__file__).resolve().parents[1] / "livrables" / "captures"
APPLICATIONS = {
    "shiny_prospective": ("http://127.0.0.1:8502", ".shiny-plot-output img"),
    "streamlit_impact": ("http://localhost:8501", "[data-testid='stVegaLiteChart'], [data-testid='stArrowVegaLiteChart']"),
}


def capturer(nom: str, url: str, attente: str) -> Path:
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page(viewport={"width": 1500, "height": 1300}, device_scale_factor=2)
        page.goto(url, wait_until="networkidle")
        page.wait_for_selector(attente, timeout=60_000)
        page.wait_for_timeout(4000)
        chemin = CAPTURES / f"{nom}.png"
        page.screenshot(path=str(chemin))
        navigateur.close()
    return chemin


if __name__ == "__main__":
    for nom in sys.argv[1:] or APPLICATIONS:
        print(capturer(nom, *APPLICATIONS[nom]))
