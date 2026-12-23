"""Captures pleine page du portfolio, sur ordinateur et sur mobile, pour la relecture visuelle.

Servir d'abord le site généré : `python3 -m http.server 8765 --bind 127.0.0.1` dans site/_site, puis :
    uv run python outils/capturer_site.py dossier_de_sortie index.html realisations/etude-impact.html
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ADRESSE = "http://127.0.0.1:8765/"
FORMATS = {"ordinateur": {"width": 1440, "height": 900}, "mobile": {"width": 390, "height": 844}}


def capturer(sortie: Path, pages: list[str]) -> None:
    sortie.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        for nom_format, taille in FORMATS.items():
            contexte = navigateur.new_context(viewport=taille, device_scale_factor=2 if nom_format == "mobile" else 1,
                                              is_mobile=nom_format == "mobile", has_touch=nom_format == "mobile")
            page = contexte.new_page()
            for chemin in pages:
                page.goto(ADRESSE + chemin, wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(500)
                nom = chemin.replace("/", "_").replace(".html", "")
                page.screenshot(path=str(sortie / f"{nom}_{nom_format}.png"), full_page=True)
                # bord droit le plus éloigné des éléments visibles, hors contenus à défilement propre
                debordement = page.evaluate("""() => {
                    let droite = 0;
                    for (const e of document.querySelectorAll('body *')) {
                        if (e.closest('.comparaison, .leaflet-container, pre, .sourceCode')) continue;
                        const r = e.getBoundingClientRect();
                        if (r.width && r.height) droite = Math.max(droite, r.right);
                    }
                    return Math.round(droite - window.innerWidth);
                }""")
                polices = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight)")
                print(f"{nom_format:10} {chemin:34} débordement horizontal : {debordement} px ; polices : {sorted(set(polices))}")
            contexte.close()
        navigateur.close()


if __name__ == "__main__":
    capturer(Path(sys.argv[1]), sys.argv[2:])
