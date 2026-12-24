"""Diagnostic territorial : agrégations PostGIS, GeoPackage, cartes et projet QGIS.

Toutes les couches diffusées respectent le secret statistique : un indicateur calculé sur moins de 5 agents est masqué.
"""

import os

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import patheffects
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from observatoire.base import moteur
from observatoire.charte import (BLANC, FOND, GRIS, GRIS_CLAIR, GRIS_FONCE, POLICE, PRUNE, TEXTE, VERT_EAU, appliquer_style,
                                 degrade, nombre)
from observatoire.config import LIVRABLES
from observatoire.projet_qgis import CLASSES_RESIDENCE, FOND_SECRET, TRAME_SECRET, ecrire_projet

SEUIL = 5
GEO = LIVRABLES / "geo"
CARTES = LIVRABLES / "cartes"
DERNIER_MOIS = "(select max(mois) from marts.dim_mois)"
DOUZE_MOIS = "mois > (select max(mois) from marts.dim_mois) - interval '12 months'"


def lire_geo(sql: str) -> gpd.GeoDataFrame:
    return gpd.read_postgis(sql, moteur(), geom_col="geom")


def communes() -> gpd.GeoDataFrame:
    g = lire_geo(f"""
        with residents as (
            select code_commune_residence as code_commune, count(*) as agents,
                   avg(duree_trajet_min) as trajet_moyen_min,
                   avg(case when duree_trajet_min > 45 then 1.0 else 0 end) as part_plus_45_min
            from marts.fct_effectifs_mensuels
            where emploi_permanent and mois = {DERNIER_MOIS}
            group by 1
        )
        select c.code_commune, c.nom_commune, c.population, c.code_epci, c.code_territoire, c.nom_territoire,
               c.densite_libelle, coalesce(r.agents, 0) as agents, r.trajet_moyen_min, r.part_plus_45_min, c.geom
        from marts.dim_commune c left join residents r using (code_commune)""")
    masque = g.agents < SEUIL
    g["agents_pour_1000_hab"] = (1000 * g.agents / g.population).round(2)
    for col in ("agents", "agents_pour_1000_hab", "trajet_moyen_min", "part_plus_45_min"):
        g[col] = g[col].astype(float).where(~masque)
    g["secret_statistique"] = masque.map({True: "oui", False: "non"})
    g["trajet_moyen_min"] = g.trajet_moyen_min.round(0)
    g["part_plus_45_min"] = g.part_plus_45_min.round(3)
    return g


def territoires() -> gpd.GeoDataFrame:
    g = lire_geo(f"""
        with residents as (
            select ag.code_territoire_residence as code_territoire, count(*) as agents_residents,
                   avg(e.duree_trajet_min) as trajet_moyen_min,
                   avg(case when e.duree_trajet_min > 45 then 1.0 else 0 end) as part_plus_45_min
            from marts.fct_effectifs_mensuels e join marts.dim_agent ag using (agent_id)
            where e.emploi_permanent and e.mois = {DERNIER_MOIS} group by 1
        ), emplois as (
            select code_territoire_site as code_territoire, count(*) as agents_en_poste
            from marts.fct_effectifs_mensuels where emploi_permanent and mois = {DERNIER_MOIS} group by 1
        ), absences as (
            select s.code_territoire, sum(a.jours_absence_sante)::numeric / sum(a.jours_presence) as taux_absenteisme_12_mois
            from marts.agg_absenteisme_mensuel a join marts.dim_site s using (code_site)
            where a.{DOUZE_MOIS} group by 1
        )
        select c.code_territoire, t.nom_territoire, sum(c.population) as population,
               r.agents_residents, e.agents_en_poste, round(r.trajet_moyen_min::numeric, 0) as trajet_moyen_min,
               round(r.part_plus_45_min, 3) as part_plus_45_min, round(a.taux_absenteisme_12_mois, 4) as taux_absenteisme_12_mois,
               st_union(c.geom) as geom
        from referentiel.communes c
        join referentiel.territoires t using (code_territoire)
        left join residents r using (code_territoire)
        left join emplois e using (code_territoire)
        left join absences a using (code_territoire)
        group by c.code_territoire, t.nom_territoire, r.agents_residents, e.agents_en_poste, r.trajet_moyen_min,
                 r.part_plus_45_min, a.taux_absenteisme_12_mois""")
    g["agents_pour_1000_hab"] = (1000 * g.agents_residents / g.population).round(2)
    g["ratio_postes_residents"] = (g.agents_en_poste / g.agents_residents).round(2)
    return g


def sites() -> gpd.GeoDataFrame:
    return lire_geo("""
        select d.code_site, d.nom_site, d.libelle_type_site, d.nom_commune, d.nom_territoire,
               d.effectif, d.etp, d.taux_absenteisme_12_mois, s.geom
        from diffusion.diff_sites d join marts.dim_site s using (code_site)""")


def flux() -> gpd.GeoDataFrame:
    # Flux domicile-travail de 5 agents ou plus, de la commune de résidence vers le site d'affectation (lignes PostGIS)
    return lire_geo(f"""
        with f as (
            select e.code_commune_residence as code_commune, e.code_site, count(*) as agents, avg(e.duree_trajet_min) as duree_min
            from marts.fct_effectifs_mensuels e
            where e.emploi_permanent and e.mois = {DERNIER_MOIS} and e.code_commune_residence <> (select code_commune from marts.dim_site s where s.code_site = e.code_site)
            group by 1, 2 having count(*) >= {SEUIL}
        )
        select f.code_commune, c.nom_commune, f.code_site, s.nom_site, f.agents, round(f.duree_min::numeric, 0) as duree_min,
               st_makeline(st_transform(st_setsrid(st_makepoint(c.lon_centre, c.lat_centre), 4326), 2154), s.geom) as geom
        from f join marts.dim_commune c using (code_commune) join marts.dim_site s using (code_site)""")


def epci() -> gpd.GeoDataFrame:
    g = lire_geo(f"""
        select e.code_epci, e.nom_epci, e.population, count(f.agent_id) as agents, e.geom
        from referentiel.epci e
        left join marts.dim_commune c on c.code_epci = e.code_epci
        left join marts.fct_effectifs_mensuels f
            on f.code_commune_residence = c.code_commune and f.emploi_permanent and f.mois = {DERNIER_MOIS}
        group by e.code_epci, e.nom_epci, e.population, e.geom""")
    g["agents"] = g.agents.astype(float).where(g.agents >= SEUIL)
    return g


def departement() -> gpd.GeoDataFrame:
    return lire_geo("select nom, geom from referentiel.departement")


# Cartes statiques : titre, légende, échelle, flèche du nord, sources et date sur chaque carte

MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
           "novembre", "décembre"]
LIMITE_TERRITOIRE = {"color": GRIS_FONCE, "lw": 0.9}
SOURCE_RH = "Observatoire RH, infocentre (données RH simulées)"
SOURCE_GEO = ("INSEE, populations légales en vigueur, et IGN, contours administratifs (API Découpage administratif, "
              "extraction du 20 décembre 2026)")


def periode() -> dict:
    """Dates des données : situation au dernier jour du dernier mois chargé, flux sur les 12 mois qui s'achèvent ce mois-là."""
    fin = pd.Timestamp(lire_geo_scalaire("select max(mois) from marts.dim_mois"))
    debut = fin - pd.DateOffset(months=11)
    dernier_jour = (fin + pd.offsets.MonthEnd(0)).day
    return {"situation": f"situation au {dernier_jour} {MOIS_FR[fin.month - 1]} {fin.year}",
            "douze_mois": f"{MOIS_FR[debut.month - 1]} {debut.year} à {MOIS_FR[fin.month - 1]} {fin.year}"}


def lire_geo_scalaire(sql: str):
    with moteur().connect() as cnx:
        return cnx.exec_driver_sql(sql).scalar()


def _fond(ax, dep, terr, remplir: bool = True) -> None:
    if remplir:
        terr.plot(ax=ax, color=FOND, edgecolor="none")
    # limites intérieures seulement, pour ne pas doubler le contour du département
    interieures = gpd.GeoSeries([terr.boundary.union_all().difference(dep.boundary.union_all().buffer(80))], crs=terr.crs)
    interieures.plot(ax=ax, zorder=3, **LIMITE_TERRITOIRE)
    dep.boundary.plot(ax=ax, color=TEXTE, lw=0.9, zorder=4)
    ax.set_axis_off()


def _echelle(ax, km: int = 20) -> None:
    """Barre d'échelle graphique en deux segments (coordonnées Lambert-93, en mètres)."""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x, y, h = x0 + 0.03 * (x1 - x0), y0 + 0.04 * (y1 - y0), 0.012 * (y1 - y0)
    moitie = km * 500
    for i, couleur in enumerate([TEXTE, BLANC]):
        ax.add_patch(Rectangle((x + i * moitie, y), moitie, h, facecolor=couleur, edgecolor=TEXTE, lw=0.6, zorder=7))
    for valeur, dx in [(0, 0), (km // 2, moitie), (km, 2 * moitie)]:
        ax.text(x + dx, y + 1.9 * h, f"{valeur} km" if valeur == km else str(valeur), ha="center", va="bottom",
                fontsize=7, color=TEXTE, zorder=7)


def _nord(ax) -> None:
    ax.annotate("", xy=(0.965, 0.97), xytext=(0.965, 0.87), xycoords="axes fraction",
                arrowprops={"facecolor": TEXTE, "edgecolor": "none", "width": 2.2, "headwidth": 8, "headlength": 9})
    ax.text(0.965, 0.835, "N", transform=ax.transAxes, ha="center", va="top", fontsize=9, fontweight="semibold", color=TEXTE)


def _habiller(fig, ax, titre: str, sous_titre: str, sources: str, note: str = "") -> None:
    _echelle(ax)
    _nord(ax)
    fig.text(0.01, 0.985, titre, fontsize=12.5, fontweight="semibold", color=PRUNE, va="top")
    fig.text(0.01, 0.94, sous_titre, fontsize=9.5, color=GRIS_FONCE, va="top")
    pied = f"Sources : {sources}.\n{note + ' ' if note else ''}Projection RGF93 Lambert-93. Réalisation : observatoire RH, décembre 2026."
    fig.text(0.01, 0.015, pied, fontsize=7, color=GRIS_FONCE, va="bottom", linespacing=1.4)


def _legende(ax, poignees, titre: str, haut: float):
    """Bloc de légende placé à droite de la carte, en coordonnées de la figure."""
    legende = ax.figure.legend(handles=poignees, title=titre, loc="upper left", bbox_to_anchor=(0.725, haut),
                               bbox_transform=ax.figure.transFigure, fontsize=8, title_fontsize=8.5, alignment="left",
                               borderaxespad=0, handlelength=2.2, labelspacing=0.7)
    legende.get_title().set_fontweight("semibold")
    return legende


def _reperes(sites: bool = True) -> list:
    poignees = []
    if sites:
        poignees.append(Line2D([], [], marker="o", ls="", markerfacecolor=VERT_EAU, markeredgecolor=TEXTE, markersize=6,
                               label="site du Département"))
    poignees += [Line2D([], [], **LIMITE_TERRITOIRE, label="limite de territoire d'action"),
                 Line2D([], [], color=TEXTE, lw=0.9, label="limite du département")]
    return poignees


def _figure(largeur: float = 10.5, hauteur: float = 6.4):
    fig = plt.figure(figsize=(largeur, hauteur))
    ax = fig.add_axes((0.01, 0.10, 0.69, 0.78))
    return fig, ax


def carte_residence(com, terr, dep, sites_g, dates) -> None:
    plt.rcParams["hatch.linewidth"] = 0.5
    fig, ax = _figure()
    bornes, libelles, palette = CLASSES_RESIDENCE
    secret = com[com.agents_pour_1000_hab.isna()]
    secret.plot(ax=ax, facecolor=FOND_SECRET, edgecolor=TRAME_SECRET, hatch="////", lw=0)
    diffusees = com[com.agents_pour_1000_hab.notna()].copy()
    diffusees["classe"] = pd.cut(diffusees.agents_pour_1000_hab, bornes, labels=False, right=False)
    for k, couleur in enumerate(palette):
        diffusees[diffusees.classe == k].plot(ax=ax, color=couleur, edgecolor=BLANC, lw=0.25)
    _fond(ax, dep, terr, remplir=False)
    sites_g.plot(ax=ax, color=VERT_EAU, markersize=14, edgecolor=TEXTE, lw=0.5, zorder=5)
    _legende(ax, _reperes(), "Repères", 0.88)
    classes = [Patch(facecolor=c, edgecolor=GRIS_CLAIR, lw=0.4, label=l) for c, l in zip(palette, libelles)]
    classes.append(Patch(facecolor=FOND_SECRET, edgecolor=TRAME_SECRET, hatch="////", lw=0.4,
                         label="moins de 5 agents résidents :\nnon diffusé (secret statistique)"))
    _legende(ax, classes, "Agents résidents\npour 1 000 habitants", 0.66)
    _habiller(fig, ax, "Lieu de résidence des agents sur emploi permanent",
              f"Agents résidents pour 1 000 habitants, par commune, {dates['situation']}",
              f"{SOURCE_RH} ; {SOURCE_GEO}", "Classes à seuils arrondis.")
    fig.savefig(CARTES / "carte_residence_agents.png")
    plt.close(fig)


def carte_absenteisme_sites(sites_g, terr, dep, dates) -> None:
    fig, ax = _figure()
    _fond(ax, dep, terr)
    for _, t in terr.iterrows():
        p = t.geom.representative_point()
        ax.annotate(t.nom_territoire, (p.x, p.y + 9000), fontsize=7.5, color=GRIS_FONCE, ha="center", va="center", zorder=6,
                    style="italic", path_effects=[patheffects.withStroke(linewidth=2.5, foreground=BLANC)])
    s = sites_g[sites_g.effectif.notna()].copy()
    s["effectif"] = s.effectif.astype(float)
    s["taux"] = s.taux_absenteisme_12_mois.astype(float)
    connus = s[s.taux.notna()]
    moyenne = (connus.taux * connus.effectif).sum() / connus.effectif.sum()
    s["couleur"] = [GRIS_CLAIR if pd.isna(t) else PRUNE if t > moyenne * 1.15 else VERT_EAU for t in s.taux]
    s = s.sort_values("effectif", ascending=False)
    k = 0.3  # surface du cercle (points²) par agent : surfaces proportionnelles aux effectifs
    s.plot(ax=ax, color=s.couleur, markersize=s.effectif * k, alpha=0.9, edgecolor=BLANC, lw=0.5, zorder=5)
    couleurs = [
        Line2D([], [], marker="o", ls="", markerfacecolor=PRUNE, markeredgecolor=BLANC, markersize=8,
               label=f"supérieur de plus de 15 % à la moyenne\ndes sites ({nombre(100 * moyenne, 1)} %)"),
        Line2D([], [], marker="o", ls="", markerfacecolor=VERT_EAU, markeredgecolor=BLANC, markersize=8, label="autres sites"),
        Line2D([], [], marker="o", ls="", markerfacecolor=GRIS_CLAIR, markeredgecolor=GRIS, markersize=8,
               label="non diffusé (secret statistique)")]
    _legende(ax, couleurs, "Taux d'absentéisme\npour raison de santé", 0.88)
    tailles = [Line2D([], [], marker="o", ls="", markerfacecolor="none", markeredgecolor=TEXTE, markeredgewidth=0.8,
                      markersize=(k * v) ** 0.5, label=f"{nombre(v)} agents") for v in (50, 250, 1000)]
    _legende(ax, tailles, "Effectif du site", 0.64)
    _legende(ax, _reperes(sites=False), "Repères", 0.36)
    _habiller(fig, ax, "Absentéisme pour raison de santé par site",
              f"Taux sur 12 mois glissants, de {dates['douze_mois']} ; effectif {dates['situation']}",
              f"{SOURCE_RH} ; BAN pour la localisation des sites ; {SOURCE_GEO}",
              "Sites de moins de 5 agents non représentés.")
    fig.savefig(CARTES / "carte_absenteisme_sites.png")
    plt.close(fig)


def largeur_flux(agents) -> float:
    """Épaisseur du trait en points, proportionnelle au nombre d'agents."""
    return 0.08 * agents


def carte_flux(flux_g, terr, dep, sites_g, dates) -> None:
    fig, ax = _figure()
    _fond(ax, dep, terr)
    f = flux_g.sort_values("agents")
    f.plot(ax=ax, color=PRUNE, linewidth=largeur_flux(f.agents.astype(float)), alpha=0.6, zorder=4, capstyle="round")
    sites_g.plot(ax=ax, color=VERT_EAU, markersize=14, edgecolor=TEXTE, lw=0.5, zorder=5)
    epaisseurs = [Line2D([], [], color=PRUNE, alpha=0.6, lw=largeur_flux(v), solid_capstyle="butt", label=f"{v} agents")
                  for v in (5, 20, 50)]
    _legende(ax, epaisseurs, "Agents par flux\n(de la commune de résidence\nau site d'affectation)", 0.88)
    _legende(ax, _reperes(), "Repères", 0.62)
    _habiller(fig, ax, "Principaux flux domicile-travail des agents sur emploi permanent",
              f"Flux de 5 agents ou plus, {dates['situation']} : {len(f)} flux, {nombre(f.agents.sum())} agents",
              f"{SOURCE_RH} ; BAN pour la localisation des sites ; {SOURCE_GEO}",
              "Hors agents travaillant dans leur commune de résidence. Traits rectilignes du centre de la commune au site.")
    fig.savefig(CARTES / "carte_flux_domicile_travail.png")
    plt.close(fig)


# Carte interactive

CLASSES_TERRITOIRES = [(0, 0.085, "moins de 8,5 %"), (0.085, 0.10, "de 8,5 % à moins de 10 %"), (0.10, 1, "10 % et plus")]
COULEURS_TERRITOIRES = degrade(3)
OPACITE_TERRITOIRES = 0.8


def _couleur_territoire(taux) -> str:
    for (bas, haut, _), couleur in zip(CLASSES_TERRITOIRES, COULEURS_TERRITOIRES):
        if pd.notna(taux) and bas <= taux < haut:
            return couleur
    return FOND_SECRET


def _pourcent(x) -> str:
    return f"{nombre(100 * float(x), 1)}\u00a0%" if pd.notna(x) else "non diffusé"


def carte_interactive(terr, sites_g, dates) -> None:
    import folium
    from branca.element import Element

    carte = folium.Map(location=[43.6, 3.45], zoom_start=9, tiles=None, control_scale=False)
    fond = fond_de_carte()
    folium.TileLayer(fond["url"], attr=fond["attribution"], name=fond["nom"], max_zoom=18, className=fond["classe"],
                     control=False).add_to(carte)
    t = terr.to_crs(4326).copy()
    t["taux_texte"] = t.taux_absenteisme_12_mois.map(_pourcent)
    for col in ("agents_residents", "agents_en_poste"):
        t[f"{col}_texte"] = t[col].map(lambda v: nombre(v) if pd.notna(v) else "non diffusé")
    t["trajet_texte"] = t.trajet_moyen_min.map(lambda v: f"{nombre(v)}\u00a0min" if pd.notna(v) else "non diffusé")
    folium.GeoJson(
        t, name="Territoires d'action : absentéisme",
        style_function=lambda f: {"fillColor": _couleur_territoire(f["properties"]["taux_absenteisme_12_mois"]),
                                  "fillOpacity": OPACITE_TERRITOIRES, "color": BLANC, "weight": 2},
        highlight_function=lambda _: {"weight": 3, "color": TEXTE},
        tooltip=folium.GeoJsonTooltip(
            fields=["nom_territoire", "taux_texte", "agents_residents_texte", "agents_en_poste_texte", "trajet_texte"],
            aliases=["Territoire", "Taux d'absentéisme des sites (12 mois)", "Agents résidents", "Agents en poste",
                     "Trajet moyen des résidents"])).add_to(carte)
    groupe = folium.FeatureGroup(name="Sites du Département").add_to(carte)
    for _, s in sites_g.to_crs(4326).sort_values("effectif", ascending=False).iterrows():
        if pd.isna(s.effectif):
            continue
        folium.CircleMarker(
            [s.geom.y, s.geom.x], radius=rayon_site(float(s.effectif)), color=TEXTE, weight=0.8, fill=True,
            fill_color=VERT_EAU, fill_opacity=0.9,
            tooltip=f"{s.nom_site}",
            popup=folium.Popup(f"<b>{s.nom_site}</b><br>{s.libelle_type_site}, {s.nom_commune}<br>Effectif : {nombre(s.effectif)} agents"
                               f"<br>Absentéisme sur 12 mois : {_pourcent(s.taux_absenteisme_12_mois)}", max_width=280)
        ).add_to(groupe)
    folium.LayerControl(collapsed=True).add_to(carte)
    carte.get_root().header.add_child(Element(_STYLE_CARTE))
    carte.get_root().html.add_child(Element(_habillage_interactif(dates)))
    carte.add_child(_echelle_interactive())
    carte.save(CARTES / "carte_interactive.html")
    capturer_carte_interactive()


def capturer_carte_interactive() -> None:
    """Capture d'écran de la carte interactive pour le portfolio (fond chargé depuis la Géoplateforme)."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page(viewport={"width": 1300, "height": 800}, device_scale_factor=2)
        page.goto((CARTES / "carte_interactive.html").resolve().as_uri(), wait_until="networkidle")
        page.wait_for_timeout(3000)
        page.mouse.move(1, 790)  # pointeur hors des territoires : aucune info-bulle ne masque la carte
        page.wait_for_timeout(500)
        page.screenshot(path=str(LIVRABLES / "captures" / "carte_interactive.png"))
        navigateur.close()


def fond_de_carte() -> dict:
    """Fond clair. CARTO Positron exige désormais une clé (variable CARTO_CLE de .env) ; sans clé, Plan IGN passé en gris,
    service public sans clé qui s'affiche aussi quand la page est ouverte en local."""
    cle = os.getenv("CARTO_CLE", "").strip()
    if cle:
        return {"url": f"https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png?key={cle}",
                "attribution": "&copy; contributeurs OpenStreetMap &copy; CARTO", "nom": "CARTO Positron", "classe": "",
                "source": "CARTO Positron, contributeurs OpenStreetMap"}
    return {"url": "https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2"
                   "&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/png&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}",
            "attribution": "Plan IGN &copy; IGN, Géoplateforme", "nom": "Plan IGN (gris)", "classe": "fond-gris",
            "source": "Plan IGN, IGN Géoplateforme, passé en gris"}


def _echelle_interactive():
    """Échelle métrique seule, ajoutée après la création de la carte Leaflet."""
    from branca.element import MacroElement, Template

    echelle = MacroElement()
    echelle._template = Template("""{% macro script(this, kwargs) %}
L.control.scale({metric: true, imperial: false, position: 'bottomleft', maxWidth: 160}).addTo({{ this._parent.get_name() }});
if (window.innerWidth < 600) { {{ this._parent.get_name() }}.setView([43.2, 3.45], 8); }
{% endmacro %}""")
    return echelle


def rayon_site(effectif: float) -> float:
    """Rayon en pixels : surface du cercle proportionnelle à l'effectif."""
    return 1.5 + 0.32 * effectif ** 0.5


_STYLE_CARTE = f"""<style>
.cadre {{ position: absolute; z-index: 1000; background: {BLANC}F0; padding: 8px 11px; border-radius: 2px;
  font-family: '{POLICE}', 'Source Sans Pro', Arial, sans-serif; color: {TEXTE}; border: 1px solid {GRIS_CLAIR}; }}
.cadre-titre {{ top: 10px; left: 55px; max-width: 520px; }}
.cadre-titre h1 {{ font-size: 16px; margin: 0 0 2px 0; font-weight: 600; color: {PRUNE}; }}
.cadre-titre p {{ font-size: 12.5px; margin: 0; color: {GRIS_FONCE}; }}
.cadre-legende {{ bottom: 30px; right: 10px; font-size: 12.5px; line-height: 1.45; min-width: 230px; }}
.cadre-legende h2 {{ font-size: 13px; font-weight: 600; margin: 6px 0 3px 0; }}
.cadre-legende h2:first-child {{ margin-top: 0; }}
.cadre-legende .ligne {{ display: flex; align-items: center; gap: 8px; }}
.cadre-legende .case {{ width: 20px; height: 13px; border: 1px solid {BLANC}; outline: 1px solid {GRIS_CLAIR}; }}
.cadre-legende .rond {{ display: inline-flex; justify-content: center; align-items: center; width: 34px; }}
.cadre-legende .rond span {{ display: block; border-radius: 50%; background: {VERT_EAU}; opacity: 0.9; border: 1px solid {TEXTE}; }}
.cadre-legende .mention {{ margin-top: 4px; color: {GRIS_FONCE}; }}
.cadre-source {{ bottom: 4px; left: 160px; right: 330px; font-size: 11px; color: {GRIS_FONCE}; padding: 4px 8px; }}
.fond-gris {{ filter: grayscale(100%) brightness(1.18) contrast(0.6); }}
path.leaflet-interactive:focus {{ outline: none; }}
.cadre-nord {{ top: 90px; left: 12px; padding: 4px 6px; text-align: center; font-size: 12px; font-weight: 600; }}
@media (max-width: 600px) {{
  .cadre-titre {{ left: 52px; right: 58px; max-width: none; padding: 5px 8px; }}
  .cadre-titre h1 {{ font-size: 13.5px; }}
  .cadre-titre p {{ display: none; }}
  .cadre-nord {{ top: 84px; }}
  .cadre-legende {{ bottom: 116px; right: 6px; font-size: 11px; line-height: 1.35; min-width: 0; padding: 5px 7px; }}
  .cadre-legende h2 {{ font-size: 11.5px; }}
  .cadre-legende .mention {{ display: none; }}
  .leaflet-control-attribution {{ font-size: 9px; }}
  .cadre-source {{ left: 6px; right: 6px; bottom: 34px; font-size: 9.5px; line-height: 1.3; }}
}}
</style>"""


def _habillage_interactif(dates) -> str:
    classes = "".join(f'<div class="ligne"><span class="case" style="background:{c};opacity:{OPACITE_TERRITOIRES}"></span>{lib}</div>'
                      for (_, _, lib), c in zip(CLASSES_TERRITOIRES, COULEURS_TERRITOIRES))
    ronds = "".join(f'<div class="ligne"><span class="rond"><span style="width:{2 * rayon_site(v):.0f}px;'
                    f'height:{2 * rayon_site(v):.0f}px"></span></span>{nombre(v)} agents</div>' for v in (50, 250, 1000))
    fleche = ('<svg width="18" height="26" viewBox="0 0 18 26" aria-hidden="true"><polygon points="9,0 17,22 9,17 1,22" '
              f'fill="{TEXTE}"/></svg>')
    return f"""
<div class="cadre cadre-titre"><h1>Absentéisme et implantation des sites par territoire d'action</h1>
<p>Taux sur 12 mois glissants, de {dates['douze_mois']} ; effectifs {dates['situation']}. Survoler un territoire, cliquer sur un site.</p></div>
<div class="cadre cadre-nord" title="Nord">{fleche}<br>N</div>
<div class="cadre cadre-legende">
<h2>Taux d'absentéisme des sites<br>du territoire (12 mois)</h2>{classes}
<h2>Sites du Département,<br>surface selon l'effectif</h2>{ronds}
<div class="ligne mention">Sites de moins de 5 agents non représentés</div>
</div>
<div class="cadre cadre-source">Sources : {SOURCE_RH} ; BAN ; {SOURCE_GEO}. Fond de carte : {fond_de_carte()["source"]}.</div>
"""


def produire() -> None:
    appliquer_style()
    GEO.mkdir(parents=True, exist_ok=True)
    CARTES.mkdir(parents=True, exist_ok=True)
    couches = {"departement": departement(), "territoires": territoires(), "epci": epci(), "communes": communes(),
               "flux_domicile_travail": flux(), "sites": sites()}
    gpkg = GEO / "diagnostic_territorial.gpkg"
    gpkg.unlink(missing_ok=True)
    for nom, couche in couches.items():
        couche.to_file(gpkg, layer=nom, driver="GPKG")
    dates = periode()
    ecrire_projet(gpkg, GEO / "diagnostic_territorial.qgz", dates, {
        "residence": f"Sources : {SOURCE_RH} ; {SOURCE_GEO}. Projection RGF93 Lambert-93. Réalisation : observatoire RH, décembre 2026.",
        "flux": f"Sources : {SOURCE_RH} ; BAN pour la localisation des sites ; {SOURCE_GEO}. Hors agents travaillant dans leur "
                "commune de résidence. Projection RGF93 Lambert-93. Réalisation : observatoire RH, décembre 2026."})
    carte_residence(couches["communes"], couches["territoires"], couches["departement"], couches["sites"], dates)
    carte_absenteisme_sites(couches["sites"], couches["territoires"], couches["departement"], dates)
    carte_flux(couches["flux_domicile_travail"], couches["territoires"], couches["departement"], couches["sites"], dates)
    carte_interactive(couches["territoires"], couches["sites"], dates)
    resume = couches["territoires"].drop(columns="geom")
    resume.to_csv(GEO / "synthese_territoires.csv", index=False)
    print(resume.to_string(index=False))


if __name__ == "__main__":
    produire()
