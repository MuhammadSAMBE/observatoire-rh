"""Génération d'une extraction SIRH simulée : postes, agents, affectations, absences, rémunérations.

Les paramètres sont calés sur des ordres de grandeur publics (panorama Relyens, rapport annuel DGAFP).
Les relations entre variables (âge, catégorie, temps de trajet et absences) sont des hypothèses de simulation.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta

import geopandas as gpd
import numpy as np
import pandas as pd
import yaml

from observatoire.config import EXTERNES, RACINE, SIMULEES, parametres

P = parametres()
DEBUT = date.fromisoformat(P["periode"]["debut"])
FIN = date.fromisoformat(P["periode"]["fin"])
N_JOURS = (FIN - DEBUT).days + 1
# décalage des tableaux journaliers : les congés longs en cours au début de la période commencent avant DEBUT
DECALAGE = 1500
DATE_CMO_90 = date(2025, 3, 1)

# grade : (catégorie, IM minimum, IM maximum, gain d'IM par an d'ancienneté), grille 2024
GRILLES = {
    "Attaché": ("A", 390, 673, 11), "Attaché principal": ("A", 500, 830, 10),
    "Ingénieur": ("A", 390, 690, 12), "Ingénieur principal": ("A", 520, 850, 10),
    "Conseiller socio-éducatif": ("A", 430, 680, 9), "Assistant socio-éducatif": ("A", 390, 625, 9),
    "Puéricultrice": ("A", 390, 660, 10), "Infirmier en soins généraux": ("A", 390, 650, 10),
    "Médecin": ("A", 530, 1027, 18), "Psychologue": ("A", 420, 760, 12),
    "Attaché de conservation": ("A", 390, 673, 11), "Bibliothécaire": ("A", 390, 673, 11),
    "Conseiller des APS": ("A", 390, 673, 11),
    "Rédacteur": ("B", 366, 503, 7), "Rédacteur principal": ("B", 400, 579, 7),
    "Technicien": ("B", 366, 503, 7), "Auxiliaire de puériculture": ("B", 366, 503, 7),
    "Assistant de conservation": ("B", 366, 503, 7), "Éducateur des APS": ("B", 366, 503, 7),
    "Animateur": ("B", 366, 503, 7),
    "Adjoint administratif": ("C", 366, 473, 4), "Adjoint technique": ("C", 366, 473, 4),
    "Adjoint technique des établissements d'enseignement": ("C", 366, 473, 4),
    "Agent de maîtrise": ("C", 368, 486, 4), "Agent social": ("C", 366, 473, 4),
    "Adjoint du patrimoine": ("C", 366, 473, 4), "Adjoint d'animation": ("C", 366, 473, 4),
}

PART_SIEGE = {"DGS": 1, "DRH": 1, "DFI": 1, "DSI": 1, "DAM": 1, "DPM": 0.6, "DEF": 0.2, "DAU": 0.4,
              "DIN": 0.3, "DAS": 0, "DRO": 0.08, "DEN": 0.3, "DED": 0.03, "DCU": 0.25, "DSJ": 0.5}

MOTIFS = pd.DataFrame([
    ("MO", "Maladie ordinaire", "Maladie ordinaire", True, True),
    ("CLM", "Congé de longue maladie", "Longue maladie, longue durée, grave maladie", True, False),
    ("CLD", "Congé de longue durée", "Longue maladie, longue durée, grave maladie", True, False),
    ("CGM", "Congé de grave maladie", "Longue maladie, longue durée, grave maladie", True, False),
    ("ACS", "Accident de service ou du travail", "Accident de service ou du travail", True, True),
    ("ATR", "Accident de trajet", "Accident de trajet", True, True),
    ("MPR", "Maladie professionnelle", "Maladie professionnelle", True, False),
    ("MAT", "Maternité", "Maternité", False, False),
    ("PAT", "Paternité et accueil de l'enfant", "Paternité", False, False),
], columns=["code_motif", "libelle_motif", "groupe_motif", "raison_sante", "compressible"])

SAISON = np.array([1.35, 1.30, 1.10, 0.95, 0.90, 0.85, 0.75, 0.60, 0.95, 1.05, 1.10, 1.25])
TENDANCE_FREQUENCE = {2023: 1.06, 2024: 1.00, 2025: 0.96, 2026: 0.95}
TENDANCE_DUREE = {2023: 0.94, 2024: 1.00, 2025: 1.05, 2026: 1.08}

PRENOMS_F = ["Marie", "Nathalie", "Isabelle", "Sylvie", "Catherine", "Sandrine", "Céline", "Julie", "Laura",
             "Camille", "Sophie", "Aurélie", "Émilie", "Christine", "Valérie", "Léa", "Manon", "Chloé", "Inès", "Sarah"]
PRENOMS_H = ["Jean", "Philippe", "Nicolas", "Christophe", "Stéphane", "David", "Julien", "Thomas", "Sébastien",
             "Laurent", "Frédéric", "Pierre", "Alexandre", "Mehdi", "Karim", "Lucas", "Hugo", "Antoine", "Yanis", "Paul"]
NOMS = ["Martin", "Bernard", "Dubois", "Garcia", "Martinez", "Lopez", "Roux", "Fabre", "Vidal", "Fournier",
        "Girard", "Bonnet", "Durand", "Mercier", "Blanc", "Guerin", "Muller", "Benali", "Sanchez", "Pujol",
        "Rouquette", "Granier", "Combes", "Fontaine", "Aubert", "Pons", "Michel", "Lefebvre", "Navarro", "Diallo"]


def jour(d: date) -> int:
    return (d - DEBUT).days


def date_du_jour(i: int) -> date:
    return DEBUT + timedelta(days=int(i))


@dataclass
class Agent:
    matricule: str
    sexe: str
    date_naissance: date
    poste_id: str
    statut: str
    quotite: float
    date_entree: date
    im_reference: int
    date_reference_im: date
    nb_enfants: int
    code_commune_residence: str = ""
    teletravail_jours: int = 0
    frailty: float = 1.0
    affectations: list = field(default_factory=list)


class Simulateur:
    def __init__(self) -> None:
        self.rng = np.random.default_rng(P["graine"])
        self.org = yaml.safe_load((RACINE / "config" / "organisation.yml").read_text(encoding="utf-8"))
        self.sites = pd.read_csv(EXTERNES / "sites_geocodes.csv", dtype={"code_commune": str})
        self.sites = self.sites[self.sites.type_site != "candidat"].reset_index(drop=True)
        self.matrice = pd.read_csv(EXTERNES / "temps_trajet_communes_sites.csv", dtype={"code_commune": str})
        self.communes = gpd.read_file(EXTERNES / "referentiel_geographique.gpkg", layer="communes",
                                      ignore_geometry=True)
        self.agents: dict[str, Agent] = {}
        self.compteur_matricule = 0
        self._preparer_residences()

    # Organisation

    def construire_postes(self) -> pd.DataFrame:
        rng, lignes = self.rng, []
        sites_par_type = {t: g.code_site.tolist() for t, g in self.sites.groupby("type_site")}
        pop = self.communes.set_index("code_commune")["population"]
        poids_sites = {t: np.array([pop[c] ** 0.4 for c in self.sites.loc[self.sites.type_site == t, "code_commune"]])
                       for t in sites_par_type}
        numero = 0
        for code_dir, d in self.org["directions"].items():
            n_postes = round(d["effectif"] * 1.05)
            parts = np.array([m[4] for m in d["metiers"]], dtype=float)
            nombres = rng.multinomial(n_postes, parts / parts.sum())
            types_hors_siege = [t for t in d["sites"] if t != "siege"]
            for metier, nombre in zip(d["metiers"], nombres):
                libelle, cat, filiere, grade, _, encadrant = metier
                for _ in range(nombre):
                    numero += 1
                    if code_dir == "DED":
                        type_site = "college" if cat == "C" else "siege"
                    elif not types_hors_siege or rng.random() < PART_SIEGE[code_dir] * (1.6 if cat == "A" else 1):
                        type_site = "siege"
                    else:
                        type_site = types_hors_siege[rng.integers(len(types_hors_siege))]
                    if type_site == "siege":
                        site = "S01"
                    else:
                        w = poids_sites[type_site]
                        site = sites_par_type[type_site][rng.choice(len(w), p=w / w.sum())]
                    lignes.append({"poste_id": f"P{numero:05d}", "code_direction": code_dir, "code_site": site,
                                   "metier": libelle, "categorie": cat, "filiere": filiere, "grade": grade,
                                   "encadrant": encadrant == "oui", "quotite_budgetaire": 1.0,
                                   "date_creation": date(2015, 1, 1), "date_suppression": None})
        self.postes = pd.DataFrame(lignes)
        # Créations de postes en solidarités (2024) et gel de postes aux routes (2025)
        for code_dir, n, quand in [("DAU", 25, date(2024, 3, 1)), ("DEF", 30, date(2024, 9, 1)), ("DIN", 10, date(2025, 1, 1))]:
            modele = self.postes[self.postes.code_direction == code_dir].sample(n, random_state=int(rng.integers(1e6)))
            for _, ligne in modele.iterrows():
                numero += 1
                nouveau = ligne.to_dict() | {"poste_id": f"P{numero:05d}", "date_creation": quand}
                self.postes.loc[len(self.postes)] = nouveau
        gel = self.postes[(self.postes.code_direction == "DRO") & (self.postes.categorie == "C")].sample(
            20, random_state=int(rng.integers(1e6))).index
        self.postes.loc[gel, "date_suppression"] = date(2025, 7, 1)
        return self.postes

    # Agents

    def _preparer_residences(self) -> None:
        pop = self.communes.set_index("code_commune")["population"]
        self.residences = {}
        for site, g in self.matrice.groupby("code_site"):
            g = g[g.code_commune.isin(pop.index)]
            self.residences[site] = (g.code_commune.to_numpy(), g.duree_min.to_numpy(),
                                     pop.loc[g.code_commune].to_numpy() ** 0.9)

    def _commune_residence(self, site: str, cat: str) -> str:
        communes, durees, poids = self.residences[site]
        tau = {"A": 22, "B": 18, "C": 14}[cat]
        w = poids * np.exp(-durees / tau)
        return communes[self.rng.choice(len(w), p=w / w.sum())]

    def _part_femmes(self, poste: pd.Series) -> float:
        if poste.filiere in ("Sociale", "Médico-sociale"):
            return 0.75 if poste.grade == "Médecin" else 0.91
        if poste.code_direction == "DRO" and poste.filiere == "Technique":
            return 0.09
        if poste.code_direction == "DED":
            return 0.45 if "cuisin" in poste.metier.lower() else 0.74
        if poste.filiere == "Technique":
            return 0.30
        return {"Administrative": 0.78, "Culturelle": 0.70, "Sportive": 0.40, "Animation": 0.62}[poste.filiere]

    def _teletravail(self, poste: pd.Series) -> int:
        non_eligibles = ("collège", "cuisin", "exploitation", "maintenance", "accueil", "espaces naturels",
                         "sportif", "animateur", "adjoint d'animation", "puéricult", "support", "chef d'équipe")
        if poste.code_direction == "DED" and poste.categorie == "C" or any(m in poste.metier.lower() for m in non_eligibles):
            return 0
        return int(self.rng.choice([0, 1, 2], p=[0.35, 0.35, 0.30]))

    def nouvel_agent(self, poste: pd.Series, date_debut: date, initial: bool) -> Agent:
        rng = self.rng
        cat = poste.categorie
        if initial:
            # au-delà de l'âge d'ouverture des droits, une partie des agents est déjà partie : population stationnaire
            while True:
                age = 22 + 42 * float(rng.beta({"A": 2.2, "B": 2.3, "C": 2.5}[cat], 1.5))
                if age <= 62.75 or (age < 67 and rng.random() < 0.62 ** (age - 62.75)):
                    break
            anciennete = float(np.clip(rng.exponential(13), 0, age - 21))
            statut = "Titulaire" if rng.random() < (0.72 if poste.grade in ("Médecin", "Ingénieur", "Psychologue") else 0.88) else "Contractuel permanent"
            if statut == "Titulaire" and anciennete < 1:
                statut = "Stagiaire"
        else:
            age = float(np.clip(rng.normal(36, 8.5), 21, 60))
            anciennete = 0.0
            tirage = rng.random()
            statut = "Titulaire" if tirage < 0.35 else ("Stagiaire" if tirage < 0.6 else "Contractuel permanent")
        naissance = date_debut - timedelta(days=int(age * 365.25))
        sexe = "F" if rng.random() < self._part_femmes(poste) else "M"
        quotite = 1.0
        if rng.random() < (0.19 if sexe == "F" else 0.04):
            quotite = float(rng.choice([0.5, 0.8, 0.9], p=[0.15, 0.6, 0.25]))
        _, im_min, im_max, pente = GRILLES[poste.grade]
        anciennete_grade = min(anciennete, rng.uniform(0, 25)) if initial else rng.uniform(0, 6)
        im = int(min(im_max, im_min + pente * anciennete_grade + rng.normal(0, 8)))
        self.compteur_matricule += 1
        agent = Agent(
            matricule=f"M{100000 + self.compteur_matricule * 7 % 900000:06d}",
            sexe=sexe, date_naissance=naissance, poste_id=poste.poste_id, statut=statut, quotite=quotite,
            date_entree=date_debut - timedelta(days=int(anciennete * 365.25)),
            im_reference=max(im_min, im), date_reference_im=date_debut,
            nb_enfants=int(rng.poisson(1.1)) if 27 < age < 58 else 0,
            code_commune_residence=self._commune_residence(poste.code_site, cat),
            teletravail_jours=self._teletravail(poste),
            frailty=float(rng.gamma(1.3, 1 / 1.3)),
        )
        # pour les agents déjà en poste, la prise de poste remonte avant le début de la période
        prise_de_poste = max(agent.date_entree, date_debut - timedelta(days=int(rng.uniform(0, 9) * 365))) if initial else date_debut
        agent.affectations.append({"poste_id": poste.poste_id, "statut": statut, "quotite": quotite,
                                   "date_debut": prise_de_poste,
                                   "date_fin": None, "motif_fin": None})
        self.agents[agent.matricule] = agent
        return agent

    # Mouvements

    def _hasard_retraite(self, age: float, naissance: date) -> float:
        age_min = 62 + min(0.75, max(0, (naissance.year - 1960) * 0.25))
        if age < age_min - 2:
            return 0.0
        if age < age_min:
            return 0.02
        if age >= 67:
            return 1.0
        return {0: 0.30, 1: 0.38, 2: 0.42, 3: 0.50, 4: 0.60}.get(int(age - age_min), 0.65)

    def simuler_mouvements(self) -> None:
        rng = self.rng
        postes = self.postes.set_index("poste_id", drop=False)
        occupant: dict[str, str | None] = {}
        recrutements: list[tuple[date, str]] = []
        for poste_id, poste in postes.iterrows():
            if poste.date_creation > DEBUT:
                recrutements.append((poste.date_creation + timedelta(days=int(rng.integers(20, 120))), poste_id))
                occupant[poste_id] = None
            elif rng.random() < 0.945:
                occupant[poste_id] = self.nouvel_agent(poste, DEBUT, initial=True).matricule
            else:
                occupant[poste_id] = None
                recrutements.append((DEBUT + timedelta(days=int(rng.integers(5, 330))), poste_id))
        mois = pd.date_range(DEBUT, FIN, freq="MS").date
        for debut_mois in mois:
            fin_mois = (pd.Timestamp(debut_mois) + pd.offsets.MonthEnd(0)).date()
            dus = [r for r in recrutements if r[0] <= fin_mois]
            recrutements = [r for r in recrutements if r[0] > fin_mois]
            for quand, poste_id in dus:
                poste = postes.loc[poste_id]
                if poste.date_suppression and quand >= poste.date_suppression:
                    continue
                occupant[poste_id] = self.nouvel_agent(poste, quand, initial=False).matricule
            for poste_id, matricule in list(occupant.items()):
                if matricule is None:
                    continue
                agent = self.agents[matricule]
                aff = agent.affectations[-1]
                if aff["date_debut"] > fin_mois:
                    continue
                poste = postes.loc[poste_id]
                age = (debut_mois - agent.date_naissance).days / 365.25
                quand = debut_mois + timedelta(days=int(rng.integers(0, (fin_mois - debut_mois).days + 1)))
                quand = max(quand, aff["date_debut"] + timedelta(days=1))
                motif = None
                h_ret = self._hasard_retraite(age, agent.date_naissance)
                if poste.date_suppression and debut_mois >= poste.date_suppression and rng.random() < 0.5:
                    motif = "Mutation interne"
                elif rng.random() < 1 - (1 - h_ret) ** (1 / 12):
                    motif = "Retraite"
                elif agent.statut == "Contractuel permanent":
                    if rng.random() < 1 - (1 - 0.07) ** (1 / 12):
                        motif = "Démission"
                    elif rng.random() < 1 - (1 - 0.06) ** (1 / 12):
                        motif = "Fin de contrat"
                    elif rng.random() < 1 - (1 - 0.10) ** (1 / 12):
                        self._changer_statut(agent, quand, "Stagiaire")
                if motif is None and agent.statut != "Contractuel permanent":
                    if rng.random() < 1 - (1 - 0.030) ** (1 / 12):
                        motif = str(rng.choice(["Mutation", "Disponibilité", "Démission", "Décès"], p=[0.6, 0.27, 0.1, 0.03]))
                if agent.statut == "Stagiaire" and (quand - aff["date_debut"]).days > 365 and motif is None:
                    self._changer_statut(agent, quand, "Titulaire")
                if motif:
                    agent.affectations[-1]["date_fin"] = quand
                    agent.affectations[-1]["motif_fin"] = motif
                    occupant[poste_id] = None
                    if poste.date_suppression and quand >= poste.date_suppression - timedelta(days=60):
                        continue
                    mediane = 14 if poste.grade == "Médecin" else {"A": 8, "B": 6, "C": 4}[poste.categorie]
                    # régulation de la masse salariale à partir de 2025 : recrutements plus lents
                    mediane *= 1.5 if quand.year >= 2025 else 1.0
                    delai = int(rng.lognormal(np.log(mediane * 30), 0.7))
                    recrutements.append((quand + timedelta(days=delai), poste_id))

    def _changer_statut(self, agent: Agent, quand: date, statut: str) -> None:
        aff = agent.affectations[-1]
        if quand <= aff["date_debut"]:
            return
        aff["date_fin"] = quand - timedelta(days=1)
        aff["motif_fin"] = "Changement de statut"
        agent.affectations.append(aff | {"statut": statut, "date_debut": quand, "date_fin": None, "motif_fin": None})
        agent.statut = statut

    # Absences

    def simuler_absences(self) -> pd.DataFrame:
        rng = self.rng
        postes = self.postes.set_index("poste_id", drop=False)
        duree_trajet = self.matrice.set_index(["code_commune", "code_site"])["duree_min"]
        effet_site = {s: float(rng.lognormal(0, 0.18)) for s in self.sites.code_site}
        arrets = []
        for agent in list(self.agents.values()):
            poste = postes.loc[agent.poste_id]
            debut = max(jour(agent.affectations[0]["date_debut"]), 0)
            fin_aff = agent.affectations[-1]["date_fin"]
            fin = min(jour(fin_aff) if fin_aff else N_JOURS - 1, N_JOURS - 1)
            if fin < debut:
                continue
            occupe = np.zeros(DECALAGE + N_JOURS + 1500, dtype=bool)
            trajet = float(duree_trajet.get((agent.code_commune_residence, poste.code_site), 25))
            agent.duree_trajet = trajet
            contractuel = agent.statut == "Contractuel permanent"

            def ajouter(code: str, j0: int, duree: int, saisie: bool = True) -> None:
                j1 = min(j0 + duree - 1, fin if fin_aff else j0 + duree - 1)
                if j0 > fin or j1 < j0 or occupe[DECALAGE + j0:DECALAGE + j1 + 1].any():
                    return
                occupe[DECALAGE + j0:DECALAGE + j1 + 1] = True
                arrets.append((agent.matricule, code, j0, j1))

            age0 = (date_du_jour(debut) - agent.date_naissance).days / 365.25
            facteur_age = float(np.clip(0.4 + 0.03 * (age0 - 30), 0.3, 2.2))
            # Congés longs, dont ceux déjà en cours au début de la période
            def conge_long(j0: int) -> None:
                if contractuel:
                    duree = int(rng.integers(90, 600))
                    code = "CGM"
                elif rng.random() < 0.72:
                    duree, code = int(np.clip(rng.lognormal(np.log(330), 0.6), 90, 1095)), "CLM"
                else:
                    duree, code = int(np.clip(rng.lognormal(np.log(480), 0.6), 120, 1460)), "CLD"
                ajouter(code, j0 if j0 >= 0 else max(-int(rng.integers(0, duree)), jour(agent.affectations[0]["date_debut"])), duree)

            if debut == 0 and agent.affectations[0]["date_debut"] <= DEBUT and rng.random() < 0.036 * facteur_age:
                conge_long(-1)
            for annee_j in range(debut, fin + 1, 365):
                if rng.random() < 0.022 * facteur_age:
                    conge_long(annee_j + int(rng.integers(0, 365)))
            # Maternité et paternité
            for annee_j in range(debut, fin + 1, 365):
                age = (date_du_jour(annee_j) - agent.date_naissance).days / 365.25
                j0 = annee_j + int(rng.integers(0, 365))
                if agent.sexe == "F" and 23 < age < 44 and rng.random() < 0.13 * np.exp(-((age - 32) / 5) ** 2):
                    duree = 112 + (14 if rng.random() < 0.35 else 0) + (70 if rng.random() < 0.08 else 0)
                    ajouter("MAT", j0, duree)
                elif agent.sexe == "M" and 24 < age < 47 and rng.random() < 0.07 * np.exp(-((age - 34) / 6) ** 2):
                    ajouter("PAT", j0, 25)
            # Accidents et maladies professionnelles
            m = poste.metier.lower()
            taux_acs = 0.17 if "exploitation" in m else 0.14 if poste.code_direction == "DED" and poste.categorie == "C" \
                else 0.12 if "maintenance" in m or "espaces naturels" in m else 0.045 if poste.filiere in ("Sociale", "Médico-sociale") else 0.022
            n_jours_actifs = fin - debut + 1
            for _ in range(rng.poisson(taux_acs * n_jours_actifs / 365)):
                ajouter("ACS", int(rng.integers(debut, fin + 1)), int(np.clip(rng.lognormal(np.log(22), 1.15), 1, 365)))
            for _ in range(rng.poisson(0.005 * (1 + trajet / 30) * n_jours_actifs / 365)):
                ajouter("ATR", int(rng.integers(debut, fin + 1)), int(np.clip(rng.lognormal(np.log(15), 1.0), 1, 300)))
            taux_mp = 0.0065 * (3 if poste.categorie == "C" and poste.filiere == "Technique" else 1) * (2 if age0 > 50 else 1)
            for _ in range(rng.poisson(taux_mp * n_jours_actifs / 365)):
                ajouter("MPR", int(rng.integers(debut, fin + 1)), int(np.clip(rng.lognormal(np.log(90), 0.8), 10, 720)))
            # Maladie ordinaire
            facteur = ({"A": 0.72, "B": 0.95, "C": 1.30}[poste.categorie]
                       * (1.12 if poste.filiere in ("Sociale", "Médico-sociale") else 1.0)
                       * (1.10 if poste.categorie == "C" and poste.filiere == "Technique" else 1.0)
                       * (1.15 if agent.sexe == "F" else 1.0)
                       * (1 - 0.05 * agent.teletravail_jours)
                       * (1 + 0.006 * (trajet - 20))
                       * effet_site[poste.code_site] * agent.frailty)
            # les arrêts en cours au 1er janvier 2023 doivent figurer dans l'extraction : on simule dès octobre 2022
            debut_mo = debut - 92 if jour(agent.affectations[0]["date_debut"]) <= -92 else debut
            for debut_mois in pd.date_range(date_du_jour(debut_mo).replace(day=1), date_du_jour(fin), freq="MS"):
                age = (debut_mois.date() - agent.date_naissance).days / 365.25
                lam = 0.92 / 12 * facteur * (0.88 + 0.008 * (age - 40)) * SAISON[debut_mois.month - 1] \
                    * TENDANCE_FREQUENCE.get(debut_mois.year, 1.08)
                j_mois = jour(debut_mois.date())
                for _ in range(rng.poisson(max(lam, 0))):
                    j0 = j_mois + int(rng.integers(0, debut_mois.days_in_month))
                    if j0 < debut_mo or j0 > fin:
                        continue
                    classe = rng.choice(7, p=[0.33, 0.24, 0.16, 0.11, 0.10, 0.045, 0.015])
                    bornes = [(1, 3), (4, 7), (8, 15), (16, 30), (31, 90), (91, 180), (181, 365)][classe]
                    duree = int(rng.integers(bornes[0], bornes[1] + 1))
                    if duree > 3:
                        duree = max(4, int(round(duree * TENDANCE_DUREE.get(debut_mois.year, 0.92))))
                    ajouter("MO", j0, duree)
        absences = pd.DataFrame(arrets, columns=["matricule", "code_motif", "j0", "j1"])
        absences["date_debut"] = [date_du_jour(j) for j in absences.j0]
        absences["date_fin"] = [date_du_jour(j) for j in absences.j1]
        self.arrets = absences
        return absences

    def generer_remplacements(self) -> None:
        rng = self.rng
        postes = self.postes.set_index("poste_id", drop=False)
        longs = self.arrets[(self.arrets.j1 - self.arrets.j0 >= 20)]
        for a in longs.itertuples():
            poste = postes.loc[self.agents[a.matricule].poste_id]
            if poste.code_direction not in ("DED", "DAS", "DRO", "DEF") or rng.random() > 0.45:
                continue
            j0 = a.j0 + int(rng.integers(2, 8))
            if j0 >= min(a.j1, N_JOURS - 1):
                continue
            remplacant = self.nouvel_agent(poste, date_du_jour(j0), initial=False)
            remplacant.statut = "Contractuel non permanent"
            remplacant.quotite = 1.0
            remplacant.affectations[0].update(statut="Contractuel non permanent", quotite=1.0,
                                              date_fin=date_du_jour(a.j1), motif_fin="Fin de contrat")
            remplacant.teletravail_jours = 0

    # Rémunérations

    def calculer_remunerations(self) -> pd.DataFrame:
        rng = self.rng
        postes = self.postes.set_index("poste_id", drop=False)
        point = np.where(pd.date_range(DEBUT, FIN, freq="MS") < pd.Timestamp("2023-07-01"), 4.85003, P["point_indice_mensuel"])
        mois = pd.date_range(DEBUT, FIN, freq="MS")
        retenues = self._taux_retenues_journalieres()
        lignes = []
        for agent in self.agents.values():
            poste = postes.loc[agent.poste_id]
            _, im_min, im_max, pente = GRILLES[poste.grade]
            ifse = {("A", True): 1150, ("A", False): 1250 if poste.grade == "Médecin" else 640,
                    ("B", True): 600, ("B", False): 420, ("C", True): 430, ("C", False): 300}[(poste.categorie, bool(poste.encadrant))]
            ifse *= float(rng.normal(1, 0.08))
            nbi = int(rng.choice([0, 10, 15, 20, 30], p=[0.82, 0.07, 0.05, 0.04, 0.02]))
            if agent.statut == "Contractuel non permanent":
                nbi, ifse = 0, ifse * 0.6
            taux_jour = retenues.get(agent.matricule)
            for aff in agent.affectations:
                d0 = max(aff["date_debut"], DEBUT)
                d1 = min(aff["date_fin"] or FIN, FIN)
                if d1 < d0:
                    continue
                titulaire = aff["statut"] in ("Titulaire", "Stagiaire")
                quotite_payee = {1.0: 1.0, 0.9: 32 / 35, 0.8: 6 / 7, 0.5: 0.5}[aff["quotite"]]
                for k, m in enumerate(mois):
                    debut_m, fin_m = m.date(), (m + pd.offsets.MonthEnd(0)).date()
                    if fin_m < d0 or debut_m > d1:
                        continue
                    jours = (min(fin_m, d1) - max(debut_m, d0)).days + 1
                    prorata = jours / m.days_in_month
                    annees = (debut_m - agent.date_reference_im).days / 365.25
                    im = int(min(im_max, agent.im_reference + max(annees, 0) * pente)) - (5 if m.year == 2023 else 0)
                    pt = point[k]
                    tib = im * pt * quotite_payee * prorata
                    montant_nbi = nbi * pt * quotite_payee * prorata
                    montant_ifse = ifse * quotite_payee * prorata
                    cia = (ifse * 0.9 * rng.uniform(0.5, 1.2) if m.month == 11 and agent.statut != "Contractuel non permanent" else 0)
                    sft = {0: 0, 1: 2.29, 2: 73.04 + 0.03 * tib, 3: 181.56 + 0.08 * tib}.get(min(agent.nb_enfants, 3), 0) * prorata
                    hs = (rng.poisson(6) * 19.5 if "exploitation" in poste.metier.lower() and m.month in (12, 1, 2) else 0)
                    retenue = 0.0
                    if taux_jour is not None:
                        j_a, j_b = jour(max(debut_m, d0)), jour(min(fin_m, d1))
                        retenue = float(taux_jour[j_a:j_b + 1].sum()) * (tib + montant_ifse) / jours
                    brut = tib + montant_nbi + montant_ifse + cia + sft + hs - retenue
                    if titulaire:
                        part_tib = tib / (tib + montant_ifse) if tib + montant_ifse else 1
                        charges = (tib + montant_nbi - retenue * part_tib) * (P["taux_cnracl_employeur"][m.year] + P["taux_autres_charges_titulaires"]) \
                            + (montant_ifse - retenue * (1 - part_tib) + cia + hs + sft) * 0.18
                    else:
                        charges = brut * P["taux_charges_contractuels"]
                    lignes.append((agent.matricule, debut_m, aff["poste_id"], aff["statut"], aff["quotite"], im,
                                   round(tib, 2), round(montant_nbi, 2), round(montant_ifse, 2), round(cia, 2),
                                   round(sft, 2), round(hs, 2), round(retenue, 2), round(brut, 2), round(charges, 2)))
        return pd.DataFrame(lignes, columns=[
            "matricule", "mois", "poste_id", "statut", "quotite", "indice_majore", "traitement_indiciaire", "nbi",
            "ifse", "cia", "sft", "heures_supplementaires", "retenue_absence", "brut_total", "charges_patronales"])

    def _taux_retenues_journalieres(self) -> dict[str, np.ndarray]:
        # Part de la rémunération journalière retenue : jour de carence, CMO à 90 % puis 50 %, CLM et CLD à 50 %
        resultat = {}
        j_cmo90 = jour(DATE_CMO_90)
        for matricule, g in self.arrets.groupby("matricule"):
            taux = np.zeros(DECALAGE + N_JOURS + 1500)
            mo = np.zeros(DECALAGE + N_JOURS + 1500)
            for a in g.itertuples():
                j0, j1 = DECALAGE + a.j0, DECALAGE + a.j1
                if a.code_motif == "MO":
                    mo[j0:j1 + 1] = 1
                    taux[j0] = 1.0
                elif a.code_motif in ("CLM", "CGM", "CLD"):
                    plein = 365 if a.code_motif != "CLD" else 1095
                    taux[j0 + plein:j1 + 1] = 0.5
            cumul = np.concatenate([[0], np.cumsum(mo)])
            idx = np.arange(len(mo))
            glissant = cumul[idx + 1] - cumul[np.maximum(idx - 364, 0)]
            mo_jours = (mo == 1) & (taux == 0)
            taux[mo_jours & (glissant > 90)] = 0.5
            taux[mo_jours & (glissant <= 90) & (idx >= DECALAGE + j_cmo90)] = 0.1
            resultat[matricule] = taux[DECALAGE:DECALAGE + N_JOURS]
        return resultat

    # Assemblage de l'extraction SIRH

    def exporter(self) -> dict[str, pd.DataFrame]:
        agents = pd.DataFrame([{
            "matricule": a.matricule, "nom": self.rng.choice(NOMS),
            "prenom": self.rng.choice(PRENOMS_F if a.sexe == "F" else PRENOMS_H), "sexe": a.sexe,
            "date_naissance": a.date_naissance, "date_entree_collectivite": a.date_entree,
            "code_commune_residence": a.code_commune_residence, "nb_enfants_a_charge": a.nb_enfants,
            "teletravail_jours_semaine": a.teletravail_jours} for a in self.agents.values()])
        affectations = pd.DataFrame([aff | {"matricule": a.matricule} for a in self.agents.values() for aff in a.affectations])
        affectations.insert(0, "affectation_id", [f"AF{i:06d}" for i in range(1, len(affectations) + 1)])
        arrets = self._decouper_prolongations(self.arrets)
        return {"agents": agents, "affectations": affectations, "postes": self.postes,
                "absences": arrets, "remunerations": self.calculer_remunerations(),
                "motifs_absence": MOTIFS, "sites": self.sites}

    def _decouper_prolongations(self, arrets: pd.DataFrame) -> pd.DataFrame:
        # Le SIRH enregistre un arrêt initial puis ses prolongations, chacune sur une ligne
        rng, lignes, numero = self.rng, [], 0
        for a in arrets.sort_values(["matricule", "j0"]).itertuples():
            numero += 1
            duree = a.j1 - a.j0 + 1
            coupures = [a.j0]
            if a.code_motif in ("MO", "ACS", "MPR", "ATR") and duree > 15:
                pas = int(rng.integers(10, 31))
                coupures = list(range(a.j0, a.j1 + 1, pas))
            elif a.code_motif in ("CLM", "CLD", "CGM"):
                coupures = list(range(a.j0, a.j1 + 1, 182))
            for rang, j in enumerate(coupures):
                j_fin = (coupures[rang + 1] - 1) if rang + 1 < len(coupures) else a.j1
                delai = int(min(rng.lognormal(np.log(3), 0.9), 90))
                lignes.append({"absence_id": f"AB{numero:06d}-{rang}", "matricule": a.matricule,
                               "code_motif": a.code_motif, "date_debut": date_du_jour(j), "date_fin": date_du_jour(j_fin),
                               "type_arret": "Initial" if rang == 0 else "Prolongation",
                               "date_saisie": date_du_jour(j) + timedelta(days=delai)})
        return pd.DataFrame(lignes)


def generer(dossier=SIMULEES / "extraction_sirh") -> dict[str, pd.DataFrame]:
    sim = Simulateur()
    sim.construire_postes()
    sim.simuler_mouvements()
    sim.simuler_absences()
    sim.generer_remplacements()
    tables = sim.exporter()
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, table in tables.items():
        table.to_parquet(dossier / f"{nom}.parquet", index=False)
    return tables


if __name__ == "__main__":
    import time
    t = time.time()
    tables = generer()
    for nom, table in tables.items():
        print(f"{nom:16s} {len(table):>8d} lignes")
    print(f"Durée : {time.time() - t:.0f} s")
