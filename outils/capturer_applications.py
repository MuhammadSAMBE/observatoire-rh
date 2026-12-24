"""Captures des applications Shiny et Streamlit pour le portfolio : un élément lisible par image.

Lancer d'abord les applications (`make shiny` et `make streamlit`), puis :
    uv run python outils/capturer_applications.py            (les deux applications)
    uv run python outils/capturer_applications.py streamlit  (une seule : shiny ou streamlit)

Les captures vont dans livrables/captures/ ; outils/visuels_site.py en tire les versions WebP du site.
"""

from pathlib import Path

from playwright.sync_api import Page, sync_playwright

CAPTURES = Path(__file__).resolve().parents[1] / "livrables" / "captures"
SHINY, STREAMLIT = "http://127.0.0.1:8502", "http://localhost:8501"
# sites d'accueil des cartes du site : Castelnau-le-Lez (accueil du portfolio), Saint-Jean-de-Védas (page de l'étude)
CARTES = {"streamlit_carte_castelnau": "Site candidat Castelnau-le-Lez",
          "streamlit_carte_saint_jean": "Site candidat Saint-Jean-de-Védas"}


def boite(page: Page, *selecteurs: str, marge: int = 0) -> dict:
    """Rectangle qui englobe les éléments désignés (premier élément visible de chaque sélecteur)."""
    rects = [page.locator(s).first.bounding_box() for s in selecteurs]
    x0, y0 = min(r["x"] for r in rects) - marge, min(r["y"] for r in rects) - marge
    x1 = max(r["x"] + r["width"] for r in rects) + marge
    y1 = max(r["y"] + r["height"] for r in rects) + marge
    return {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}


def streamlit(navigateur) -> list[Path]:
    produits = []
    # tableau des effets dans une fenêtre étroite, pour un texte lisible une fois réduit
    page = navigateur.new_page(viewport={"width": 1050, "height": 1400}, device_scale_factor=2)
    page.goto(STREAMLIT, wait_until="networkidle")
    page.wait_for_selector("[data-testid='stTable']", timeout=60_000)
    page.wait_for_timeout(3000)
    chemin = CAPTURES / "streamlit_tableau.png"
    page.locator("[data-testid='stTable']").first.screenshot(path=str(chemin))
    produits.append(chemin)
    page.close()
    page = navigateur.new_page(viewport={"width": 1600, "height": 2000}, device_scale_factor=2)
    page.goto(STREAMLIT, wait_until="networkidle")
    page.wait_for_selector("iframe", timeout=60_000)
    page.wait_for_timeout(3000)
    for nom, site in CARTES.items():
        page.get_by_test_id("stSelectbox").first.click()
        page.get_by_role("option", name=site).click()
        page.wait_for_timeout(4000)
        carte = page.frame_locator("iframe[title='streamlit_folium.st_folium']")
        carte.locator(".leaflet-control-zoom").evaluate("e => e.style.display = 'none'")
        page.wait_for_timeout(1500)
        chemin = CAPTURES / f"{nom}.png"
        legende = "[data-testid='stMarkdown']:has-text('Site d\\'accueil')"
        page.get_by_text("Cercles : communes de résidence").evaluate("e => e.style.visibility = 'hidden'")
        zone = boite(page, "iframe[title='streamlit_folium.st_folium']", legende, marge=8)
        zone["height"] += 24  # le plus grand rond de la légende déborde de son bloc
        page.screenshot(path=str(chemin), clip=zone)
        produits.append(chemin)
    page.close()
    # fenêtre de téléphone, très haute pour que la carte et sa légende y tiennent sans défilement ;
    # le choix du site passe par la barre latérale, refermée avant la capture
    page = navigateur.new_page(viewport={"width": 480, "height": 2600}, device_scale_factor=2)
    page.goto(STREAMLIT, wait_until="networkidle")
    page.wait_for_selector("iframe", timeout=60_000)
    page.wait_for_timeout(3000)
    for nom, site in CARTES.items():
        page.get_by_test_id("stExpandSidebarButton").click()
        page.wait_for_timeout(800)
        page.get_by_test_id("stSelectbox").first.click()
        page.get_by_role("option", name=site, exact=True).click()
        page.wait_for_timeout(3000)
        page.get_by_test_id("stSidebarCollapseButton").first.click(force=True)
        page.wait_for_timeout(2500)
        carte = page.frame_locator("iframe[title='streamlit_folium.st_folium']")
        carte.locator(".leaflet-control-zoom").evaluate("e => e.style.display = 'none'")
        page.get_by_text("Cercles : communes de résidence").evaluate("e => e.style.visibility = 'hidden'")
        legende = "[data-testid='stMarkdown']:has-text('Site d\\'accueil')"
        zone = boite(page, "iframe[title='streamlit_folium.st_folium']", legende, marge=8)
        zone["height"] += 24
        chemin = CAPTURES / f"{nom}_etroit.png"
        page.screenshot(path=str(chemin), clip=zone)
        produits.append(chemin)
    page.close()
    return produits


def shiny(navigateur) -> list[Path]:
    produits = []
    # fenêtre étroite : les graphiques gardent un texte lisible une fois réduits sur le site
    page = navigateur.new_page(viewport={"width": 1100, "height": 1300}, device_scale_factor=2)
    page.goto(SHINY, wait_until="networkidle")
    page.wait_for_selector(".shiny-plot-output img", timeout=60_000)
    page.wait_for_timeout(2000)
    for nom, titre in [("shiny_departs", "Départs attendus par année et par catégorie"),
                       ("shiny_categories", "Détail par catégorie")]:
        chemin = CAPTURES / f"{nom}.png"
        page.locator(".card", has=page.locator(".card-header", has_text=titre)).first.screenshot(path=str(chemin))
        produits.append(chemin)
    page.close()
    # fenêtre de téléphone : graphique des départs pour les petits écrans du site
    page = navigateur.new_page(viewport={"width": 480, "height": 1400}, device_scale_factor=2)
    page.goto(SHINY, wait_until="networkidle")
    page.wait_for_selector(".shiny-plot-output img", timeout=60_000)
    page.wait_for_timeout(2000)
    chemin = CAPTURES / "shiny_departs_etroit.png"
    page.locator(".card", has=page.locator(".card-header", has_text="Départs attendus par année et par catégorie")).first \
        .screenshot(path=str(chemin))
    produits.append(chemin)
    if page.locator(".navbar-toggle").is_visible():  # menu replié sur un écran étroit
        page.locator(".navbar-toggle").click()
        page.wait_for_timeout(600)
    page.get_by_role("tab", name="Pyramide des âges").click()
    page.get_by_label("Dans 10 ans").check()
    page.wait_for_timeout(3000)
    chemin = CAPTURES / "shiny_pyramide_10_ans_etroit.png"
    page.locator(".card", has=page.locator("#pyramide")).first.screenshot(path=str(chemin))
    produits.append(chemin)
    page.close()
    # fenêtre plus large pour la pyramide : sa carte devient presque carrée
    page = navigateur.new_page(viewport={"width": 1500, "height": 1300}, device_scale_factor=2)
    page.goto(SHINY, wait_until="networkidle")
    page.wait_for_selector(".shiny-plot-output img", timeout=60_000)
    page.get_by_role("tab", name="Pyramide des âges").click()
    page.get_by_label("Dans 10 ans").check()
    page.wait_for_timeout(3000)
    chemin = CAPTURES / "shiny_pyramide_10_ans.png"
    page.locator(".card", has=page.locator("#pyramide")).first.screenshot(path=str(chemin))
    produits.append(chemin)
    page.close()
    return produits


if __name__ == "__main__":
    import sys

    choix = sys.argv[1:] or ["shiny", "streamlit"]
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        for application in choix:
            for chemin in {"shiny": shiny, "streamlit": streamlit}[application](navigateur):
                print(chemin)
        navigateur.close()
