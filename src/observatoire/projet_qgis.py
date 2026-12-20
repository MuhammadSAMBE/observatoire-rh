"""Écriture d'un projet QGIS (.qgz) et des styles QML, sans dépendre de PyQGIS.

Le projet référence le GeoPackage par un chemin relatif : il s'ouvre tel quel après téléchargement du dossier.
Les styles sont aussi enregistrés dans la table layer_styles du GeoPackage, pour qu'une couche ajoutée seule
garde la charte.
"""

import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import geopandas as gpd

from observatoire.charte import BLANC, FOND, GRIS, GRIS_FONCE, POLICE, PRUNE, TEXTE, VERT_EAU, degrade

VERSION_QGIS = "3.34.0-Prizren"

SRS = """<spatialrefsys nativeFormat="Wkt">
  <wkt></wkt>
  <proj4>+proj=lcc +lat_0=46.5 +lon_0=3 +lat_1=49 +lat_2=44 +x_0=700000 +y_0=6600000 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs</proj4>
  <srsid>145</srsid><srid>2154</srid><authid>EPSG:2154</authid>
  <description>RGF93 v1 / Lambert-93</description>
  <projectionacronym>lcc</projectionacronym><ellipsoidacronym>EPSG:7019</ellipsoidacronym>
  <geographicflag>false</geographicflag>
</spatialrefsys>"""


def rgba(couleur: str, alpha: int = 255) -> str:
    c = couleur.lstrip("#")
    return f"{int(c[0:2], 16)},{int(c[2:4], 16)},{int(c[4:6], 16)},{alpha}"


def options(**valeurs) -> str:
    lignes = "".join(f'<Option name="{k}" value={quoteattr(str(v))} type="QString"/>' for k, v in valeurs.items())
    return f'<Option type="Map">{lignes}</Option>'


def symbole_surface(nom: str, remplissage: str | None, contour: str, epaisseur: float, alpha: int = 255) -> str:
    style = "solid" if remplissage else "no"
    return (f'<symbol type="fill" name="{nom}" alpha="1" clip_to_extent="1" force_rhr="0">'
            '<layer class="SimpleFill" enabled="1" locked="0" pass="0">'
            + options(color=rgba(remplissage or BLANC, alpha), style=style, outline_color=rgba(contour),
                      outline_width=epaisseur, outline_width_unit="MM", outline_style="solid", joinstyle="bevel")
            + "</layer></symbol>")


def symbole_hachure(nom: str, fond: str, trait: str) -> str:
    """Surface hachurée : fond clair et hachures obliques, pour les valeurs non diffusées."""
    sous_symbole = (f'<symbol type="line" name="@{nom}@1" alpha="1" clip_to_extent="1" force_rhr="0">'
                    '<layer class="SimpleLine" enabled="1" locked="0" pass="0">'
                    + options(line_color=rgba(trait), line_width=0.18, line_width_unit="MM", line_style="solid")
                    + "</layer></symbol>")
    return (f'<symbol type="fill" name="{nom}" alpha="1" clip_to_extent="1" force_rhr="0">'
            '<layer class="SimpleFill" enabled="1" locked="0" pass="0">'
            + options(color=rgba(fond), style="solid", outline_color=rgba(trait), outline_width=0.1, outline_width_unit="MM",
                      outline_style="solid", joinstyle="bevel")
            + '</layer><layer class="LinePatternFill" enabled="1" locked="0" pass="0">'
            + options(angle=45, distance=1.6, distance_unit="MM", line_width=0.18, line_width_unit="MM", color=rgba(trait),
                      offset=0, offset_unit="MM")
            + sous_symbole + "</layer></symbol>")


def symbole_rond(nom: str, couleur: str, taille: float) -> str:
    return (f'<symbol type="marker" name="{nom}" alpha="0.9" clip_to_extent="1" force_rhr="0">'
            '<layer class="SimpleMarker" enabled="1" locked="0" pass="0">'
            + options(name="circle", color=rgba(couleur), outline_color=rgba(TEXTE), outline_width=0.25,
                      outline_width_unit="MM", size=taille, size_unit="MM")
            + "</layer></symbol>")


def symbole_trait(nom: str, couleur: str, epaisseur: float) -> str:
    return (f'<symbol type="line" name="{nom}" alpha="0.6" clip_to_extent="1" force_rhr="0">'
            '<layer class="SimpleLine" enabled="1" locked="0" pass="0">'
            + options(line_color=rgba(couleur), line_width=epaisseur, line_width_unit="MM", capstyle="round", line_style="solid")
            + "</layer></symbol>")


def rendu_regles(regles: list[tuple[str, str, str]]) -> str:
    """Rendu à règles : (filtre, libellé, symbole XML) ; l'ordre des règles est celui de la légende."""
    xml_regles = "".join(f'<rule key="{{regle-{i}}}" filter={quoteattr(filtre)} symbol="{i}" label={quoteattr(libelle)}/>'
                         for i, (filtre, libelle, _) in enumerate(regles))
    symboles = "".join(symbole.replace('name="NOM"', f'name="{i}"').replace('name="@NOM@', f'name="@{i}@')
                       for i, (_, _, symbole) in enumerate(regles))
    return (f'<renderer-v2 type="RuleRenderer" symbollevels="0" enableorderby="0" forceraster="0">'
            f'<rules key="{{racine}}">{xml_regles}</rules><symbols>{symboles}</symbols></renderer-v2>')


def rendu_classes(attribut: str, classes: list[tuple[float, float, str, str]]) -> str:
    """Rendu gradué où chaque classe a son propre symbole (taille ou épaisseur) : (bas, haut, libellé, symbole XML)."""
    plages = "".join(f'<range lower="{a}" upper="{b}" symbol="{i}" label={quoteattr(lib)} render="true"/>'
                     for i, (a, b, lib, _) in enumerate(classes))
    symboles = "".join(s.replace('name="NOM"', f'name="{i}"') for i, (_, _, _, s) in enumerate(classes))
    return (f'<renderer-v2 type="graduatedSymbol" attr="{attribut}" graduatedMethod="GraduatedSize" symbollevels="0" '
            f'enableorderby="0" forceraster="0"><ranges>{plages}</ranges><symbols>{symboles}</symbols>'
            '<mode name="manual"/></renderer-v2>')


def rendu_simple(symbole: str) -> str:
    return f'<renderer-v2 type="singleSymbol" symbollevels="0" enableorderby="0" forceraster="0"><symbols>{symbole}</symbols></renderer-v2>'


def etiquettes(champ: str, taille: float, couleur: str, placement: int) -> str:
    return (f'<labeling type="simple"><settings calloutType="simple">'
            f'<text-style fieldName="{champ}" isExpression="0" fontFamily="{POLICE}" fontSize="{taille}" fontSizeUnit="Point" '
            f'textColor="{rgba(couleur)}" fontWeight="63" fontItalic="0" textOpacity="1" namedStyle="Semibold">'
            f'<text-buffer bufferDraw="1" bufferSize="0.8" bufferSizeUnits="MM" bufferColor="{rgba(BLANC)}" bufferOpacity="0.8"/>'
            '</text-style><text-format wrapChar="" multilineAlign="1" autoWrapLength="18"/>'
            f'<placement placement="{placement}" dist="0" priority="5"/>'
            '<rendering scaleVisibility="0" obstacle="1" limitNumLabels="0" displayAll="0"/></settings></labeling>')


# Classes de la carte de résidence, communes au projet QGIS et à la carte statique. Une commune diffusée compte
# au moins 5 agents, d'où l'absence de classe sous 1 pour 1 000 habitants.
CLASSES_RESIDENCE = ([0, 2, 5, 10, float("inf")],
                     ["moins de 2", "de 2 à moins de 5", "de 5 à moins de 10", "10 et plus"],
                     degrade(4))
FOND_SECRET, TRAME_SECRET = FOND, GRIS


def _regles_residence() -> list[tuple[str, str, str]]:
    bornes, libelles, couleurs = CLASSES_RESIDENCE
    champ = '"agents_pour_1000_hab"'
    regles = []
    for bas, haut, libelle, couleur in zip(bornes, bornes[1:], libelles, couleurs):
        filtre = f"{champ} >= {bas}" + (f" AND {champ} < {haut}" if haut != float("inf") else "")
        regles.append((filtre, libelle, symbole_surface("NOM", couleur, BLANC, 0.15)))
    regles.append((f"{champ} IS NULL", "moins de 5 agents résidents : non diffusé (secret statistique)",
                   symbole_hachure("NOM", FOND_SECRET, TRAME_SECRET)))
    return regles


TAILLES_SITES = [(5, 50, "de 5 à 49 agents", 2.0), (50, 250, "de 50 à 249 agents", 3.2),
                 (250, 1000, "de 250 à 999 agents", 5.0), (1000, 100000, "1 000 agents et plus", 8.0)]
EPAISSEURS_FLUX = [(5, 10, "de 5 à 9 agents", 0.25), (10, 20, "de 10 à 19 agents", 0.6),
                   (20, 50, "de 20 à 49 agents", 1.2), (50, 100000, "50 agents et plus", 2.2)]

COUCHES = [
    # nom de couche, libellé, géométrie, rendu, étiquettes, visible
    ("sites", "Sites du Département, selon l'effectif", "Point",
     rendu_classes("effectif", [(a, b, lib, symbole_rond("NOM", VERT_EAU, taille)) for a, b, lib, taille in TAILLES_SITES]),
     None, True),
    ("flux_domicile_travail", "Flux domicile-travail, agents par flux (5 ou plus)", "Line",
     rendu_classes("agents", [(a, b, lib, symbole_trait("NOM", PRUNE, e)) for a, b, lib, e in EPAISSEURS_FLUX]),
     None, True),
    ("communes", "Agents résidents pour 1 000 habitants", "Polygon", rendu_regles(_regles_residence()), None, True),
    ("epci", "EPCI", "Polygon", rendu_simple(symbole_surface("0", None, GRIS, 0.3)), None, False),
    ("territoires", "Limite de territoire d'action", "Polygon",
     rendu_simple(symbole_surface("0", None, GRIS_FONCE, 0.35)), etiquettes("nom_territoire", 9, GRIS_FONCE, 1), True),
    ("departement", "Limite du département", "Polygon", rendu_simple(symbole_surface("0", None, TEXTE, 0.5)), None, True),
]


def _qml(rendu: str, etiquette: str | None) -> str:
    return (f'<!DOCTYPE qgis PUBLIC "http://mrcc.com/qgis.dtd" "SYSTEM"><qgis version="{VERSION_QGIS}" '
            f'styleCategories="Symbology|Labeling" labelsEnabled="{1 if etiquette else 0}">{rendu}{etiquette or ""}</qgis>')


def _enregistrer_styles(gpkg: Path) -> None:
    with sqlite3.connect(gpkg) as cnx:
        cnx.execute("""create table if not exists layer_styles (id integer primary key autoincrement, f_table_catalog text,
            f_table_schema text, f_table_name text, f_geometry_column text, styleName text, styleQML text, styleSLD text,
            useAsDefault boolean, description text, owner text, ui text, update_time datetime default current_timestamp)""")
        cnx.execute("delete from layer_styles")
        for nom, libelle, _, rendu, etiquette, _ in COUCHES:
            cnx.execute("insert into layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, styleName, "
                        "styleQML, styleSLD, useAsDefault, description, owner) values ('', '', ?, 'geom', ?, ?, '', 1, ?, '')",
                        (nom, f"charte_{nom}", _qml(rendu, etiquette), libelle))
            cnx.execute("insert or ignore into gpkg_contents (table_name, data_type, identifier) values ('layer_styles', 'attributes', 'layer_styles')")


# Mises en page : identifiants des éléments, en coordonnées de page A4 paysage (millimètres)
TYPE_PAGE, TYPE_CARTE, TYPE_IMAGE, TYPE_TEXTE, TYPE_LEGENDE, TYPE_ECHELLE = 65638, 65639, 65640, 65641, 65642, 65646
FLECHE_NORD = ":/images/north_arrows/layout_default_north_arrow.svg"


def _element(type_: int, uuid: str, nom: str, x: float, y: float, l: float, h: float, attributs: str = "", contenu: str = "",
             z: int = 1) -> str:
    return (f'<LayoutItem type="{type_}" uuid="{{{uuid}}}" templateUuid="{{{uuid}}}" id={quoteattr(nom)} referencePoint="0" '
            f'position="{x},{y},mm" positionOnPage="{x},{y},mm" size="{l},{h},mm" itemRotation="0" groupUuid="" zValue="{z}" '
            f'visibility="1" positionLock="false" excludeFromExports="0" opacity="1" frame="false" background="false" '
            f'blendMode="0" {attributs}><FrameColor red="0" green="0" blue="0" alpha="255"/>'
            f'<BackgroundColor red="255" green="255" blue="255" alpha="255"/>{contenu}</LayoutItem>')


def _texte(uuid: str, nom: str, texte: str, x, y, l, h, taille: float, gras: bool = False, couleur: str = TEXTE) -> str:
    style = (f'<text-style fontFamily="{POLICE}" fontSize="{taille}" fontSizeUnit="Point" fontWeight="{75 if gras else 50}" '
             f'fontItalic="0" textColor="{rgba(couleur)}" textOpacity="1" namedStyle="{"Bold" if gras else "Regular"}">'
             '<text-buffer bufferDraw="0"/></text-style>')
    return _element(TYPE_TEXTE, uuid, nom, x, y, l, h,
                    f'labelText={quoteattr(texte)} htmlState="0" marginX="0" marginY="0" halign="1" valign="32"', style, z=3)


def mise_en_page(nom: str, titre: str, sous_titre: str, couches: list[str], sources: str, emprise, identifiants: dict) -> str:
    cle = nom.lower().replace(" ", "-")
    carte_uuid = f"carte-{cle}"
    # emprise du département élargie au rapport largeur / hauteur du cadre de carte
    largeur_carte, hauteur_carte = 200.0, 162.0
    xmin, ymin, xmax, ymax = emprise
    cx, cy, dx, dy = (xmin + xmax) / 2, (ymin + ymax) / 2, xmax - xmin, ymax - ymin
    if dx / dy > largeur_carte / hauteur_carte:
        dy = dx * hauteur_carte / largeur_carte
    else:
        dx = dy * largeur_carte / hauteur_carte
    couches_xml = "".join(f'<Layer source="./diagnostic_territorial.gpkg|layername={c}" provider="ogr" '
                          f'name={quoteattr(c)}>{identifiants[c]}</Layer>' for c in couches)
    carte = _element(TYPE_CARTE, carte_uuid, "Carte", 8, 26, largeur_carte, hauteur_carte,
                     'keepLayerSet="true" followPreset="false" followPresetName="" drawCanvasItems="true" mapRotation="0" '
                     'labelMargin="0,mm" isTemporal="0"',
                     f'<Extent xmin="{cx - dx / 2}" ymin="{cy - dy / 2}" xmax="{cx + dx / 2}" ymax="{cy + dy / 2}"/>'
                     f'<crs>{SRS}</crs><LayerSet>{couches_xml}</LayerSet><AtlasMap atlasDriven="0" scalingMode="2" margin="0.1"/>')
    legende = _element(TYPE_LEGENDE, f"legende-{cle}", "Légende", 214, 26, 76, 150,
                       f'title="Légende" map_uuid="{{{carte_uuid}}}" legendFilterByMap="1" legendFilterByAtlas="0" '
                       'resizeToContents="1" columnCount="1" splitLayer="0" equalColumnWidth="0" symbolWidth="7" '
                       'symbolHeight="4" wrapChar="" fontColor="{TEXTE.lower()}"', z=2)
    echelle = _element(TYPE_ECHELLE, f"echelle-{cle}", "Échelle", 12, 174, 60, 10,
                       f'mapUuid="{{{carte_uuid}}}" style="Single Box" unitType="km" unitLabel="km" numSegments="2" '
                       'numSegmentsLeft="0" numSubdivisions="1" numUnitsPerSegment="10" segmentSizeMode="0" '
                       'numMapUnitsPerScaleBarUnit="1000" height="2" labelBarSpace="1.5" boxContentSpace="1" alignment="0" '
                       'outlineWidth="0.3"', z=3)
    nord = _element(TYPE_IMAGE, f"nord-{cle}", "Flèche du nord", 192, 30, 10, 14,
                    f'file="{FLECHE_NORD}" pictureWidth="10" pictureHeight="14" resizeMode="0" anchorPoint="0" '
                    f'svgFillColor="{rgba(TEXTE)}" svgBorderColor="{rgba(TEXTE)}" svgBorderWidth="0.2" mode="0" '
                    f'northMode="0" northOffset="0" mapUuid="{{{carte_uuid}}}" pictureRotation="0"', z=3)
    page = _element(TYPE_PAGE, f"page-{cle}", "", 0, 0, 297, 210, z=0)
    return (f'<Layout name={quoteattr(nom)} units="mm" printResolution="300" worldFileMap="">'
            f'<PageCollection>{page}<GuideCollection visible="1"/></PageCollection>'
            + carte + legende + echelle + nord
            + _texte(f"titre-{cle}", "Titre", titre, 8, 6, 280, 10, 18, gras=True, couleur=PRUNE)
            + _texte(f"sous-titre-{cle}", "Sous-titre", sous_titre, 8, 16, 280, 8, 11, couleur=GRIS_FONCE)
            + _texte(f"sources-{cle}", "Sources", sources, 8, 192, 282, 14, 7.5, couleur=GRIS_FONCE)
            + "</Layout>")


def ecrire_projet(gpkg: Path, chemin_qgz: Path, dates: dict | None = None, sources: dict | None = None) -> None:
    _enregistrer_styles(gpkg)
    styles = gpkg.parent / "styles"
    styles.mkdir(exist_ok=True)
    emprise = gpd.read_file(gpkg, layer="departement").total_bounds
    xmin, ymin, xmax, ymax = emprise[0] - 5000, emprise[1] - 5000, emprise[2] + 5000, emprise[3] + 5000
    arbre, couches_xml, ordre, identifiants = [], [], [], {}
    for nom, libelle, geometrie, rendu, etiquette, visible in COUCHES:
        identifiant = f"{nom}_{datetime(2026, 1, 1):%Y%m%d}"
        identifiants[nom] = identifiant
        source = f"./{gpkg.name}|layername={nom}"
        (styles / f"{nom}.qml").write_text(_qml(rendu, etiquette), encoding="utf-8")
        arbre.append(f'<layer-tree-layer id="{identifiant}" name={quoteattr(libelle)} checked="{"Qt::Checked" if visible else "Qt::Unchecked"}" '
                     f'expanded="1" source="{escape(source)}" providerKey="ogr"><customproperties/></layer-tree-layer>')
        ordre.append(f'<layer id="{identifiant}"/>')
        couches_xml.append(
            f'<maplayer type="vector" geometry="{geometrie}" autoRefreshEnabled="0" labelsEnabled="{1 if etiquette else 0}" '
            'simplifyDrawingHints="1" simplifyMaxScale="1" simplifyAlgorithm="0" simplifyLocal="1" simplifyDrawingTol="1" '
            'hasScaleBasedVisibilityFlag="0" readOnly="0" refreshOnNotifyEnabled="0" styleCategories="AllStyleCategories">'
            f'<extent><xmin>{xmin}</xmin><ymin>{ymin}</ymin><xmax>{xmax}</xmax><ymax>{ymax}</ymax></extent>'
            f'<id>{identifiant}</id><datasource>{escape(source)}</datasource>'
            f'<layername>{escape(libelle)}</layername><srs>{SRS}</srs>'
            '<provider encoding="UTF-8">ogr</provider>'
            f'{rendu}{etiquette or ""}'
            '<customproperties><Option type="Map"><Option name="embeddedWidgets/count" value="0" type="int"/></Option></customproperties>'
            '<blendMode>0</blendMode><featureBlendMode>0</featureBlendMode><layerOpacity>1</layerOpacity>'
            '</maplayer>')
    dates = dates or {"situation": "", "douze_mois": ""}
    sources = sources or {"residence": "", "flux": ""}
    mises_en_page = (
        mise_en_page("Résidence des agents", "Lieu de résidence des agents sur emploi permanent",
                     f"Agents résidents pour 1 000 habitants, par commune, {dates['situation']}",
                     ["sites", "communes", "territoires", "departement"], sources["residence"], emprise, identifiants)
        + mise_en_page("Flux domicile-travail", "Principaux flux domicile-travail des agents sur emploi permanent",
                       f"Flux de 5 agents ou plus, de la commune de résidence au site d'affectation, {dates['situation']}",
                       ["sites", "flux_domicile_travail", "territoires", "departement"], sources["flux"], emprise, identifiants))
    qgs = f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis projectname="Diagnostic territorial RH" version="{VERSION_QGIS}">
  <homePath path=""/>
  <title>Diagnostic territorial RH, Département fictif (données simulées)</title>
  <projectCrs>{SRS}</projectCrs>
  <layer-tree-group><customproperties/>{''.join(arbre)}<custom-order enabled="0"/></layer-tree-group>
  <mapcanvas name="theMapCanvas" annotationsVisible="1">
    <units>meters</units>
    <extent><xmin>{xmin}</xmin><ymin>{ymin}</ymin><xmax>{xmax}</xmax><ymax>{ymax}</ymax></extent>
    <rotation>0</rotation>
    <destinationsrs>{SRS}</destinationsrs>
    <rendermaptile>0</rendermaptile>
  </mapcanvas>
  <projectlayers>{''.join(couches_xml)}</projectlayers>
  <layerorder>{''.join(ordre)}</layerorder>
  <Layouts>{mises_en_page}</Layouts>
  <properties>
    <Paths><Absolute type="bool">false</Absolute></Paths>
    <Gui><CanvasColorRedPart type="int">{int(BLANC[1:3], 16)}</CanvasColorRedPart><CanvasColorGreenPart type="int">{int(BLANC[3:5], 16)}</CanvasColorGreenPart><CanvasColorBluePart type="int">{int(BLANC[5:7], 16)}</CanvasColorBluePart></Gui>
  </properties>
</qgis>
"""
    with zipfile.ZipFile(chemin_qgz, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(chemin_qgz.with_suffix(".qgs").name, qgs)
