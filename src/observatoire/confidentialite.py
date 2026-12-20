"""Pseudonymisation des extractions et secret statistique des résultats diffusés."""

import hashlib
import hmac
import os

import numpy as np
import pandas as pd

from observatoire.config import parametres

SEUIL = parametres()["secret_statistique"]["seuil"]
MARQUE_SECRET = "s"


def _cle() -> bytes:
    cle = os.getenv("CLE_PSEUDONYMISATION")
    if not cle or cle.startswith("remplacer"):
        raise RuntimeError("CLE_PSEUDONYMISATION absente du fichier .env")
    return cle.encode()


def pseudonyme(matricule: str, cle: bytes | None = None) -> str:
    # HMAC plutôt qu'un simple hachage : sans la clé, impossible de retrouver un matricule par essais successifs
    empreinte = hmac.new(cle or _cle(), matricule.encode(), hashlib.sha256).hexdigest()
    return "A" + empreinte[:12].upper()


def pseudonymiser(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    cle = _cle()
    correspondance = {m: pseudonyme(m, cle) for m in tables["agents"]["matricule"].dropna().unique()}
    sortie = {}
    for nom, table in tables.items():
        table = table.copy()
        if "matricule" in table.columns:
            table.insert(0, "agent_id", table.pop("matricule").map(correspondance))
        if nom == "agents":
            table = table.drop(columns=["nom", "prenom"])
            # minimisation : la date de naissance est ramenée au premier jour du mois
            naissance = pd.to_datetime(table.pop("date_naissance"), errors="coerce")
            table.insert(2, "mois_naissance", naissance.dt.to_period("M").dt.to_timestamp().dt.date)
        sortie[nom] = table
    return sortie


def appliquer_secret(table: pd.DataFrame, colonne_effectif: str, colonnes_valeurs: list[str] | None = None,
                     seuil: int = SEUIL, groupe_secondaire: list[str] | None = None) -> pd.DataFrame:
    """Masque les cellules calculées sur moins de `seuil` agents.

    Avec `groupe_secondaire`, applique aussi un secret secondaire : dans chaque groupe où une seule cellule
    est masquée, la plus petite cellule restante l'est aussi, pour qu'on ne puisse pas la retrouver par différence
    avec le total.
    """
    table = table.copy()
    colonnes = [colonne_effectif] + (colonnes_valeurs or [])
    masque = table[colonne_effectif] < seuil
    if groupe_secondaire:
        cles = groupe_secondaire[0] if len(groupe_secondaire) == 1 else groupe_secondaire
        for _, idx in table.groupby(cles).groups.items():
            masques = masque.loc[idx]
            if masques.sum() == 1 and len(idx) > 1:
                restants = table.loc[idx][~masques]
                masque.loc[restants[colonne_effectif].idxmin()] = True
    for c in colonnes:
        table[c] = table[c].astype(object)
        table.loc[masque, c] = MARQUE_SECRET
    table["secret_statistique"] = np.where(masque, "oui", "non")
    return table


def verifier_secret(table: pd.DataFrame, colonne_effectif: str, seuil: int = SEUIL) -> bool:
    valeurs = pd.to_numeric(table[colonne_effectif], errors="coerce")
    return bool(((valeurs >= seuil) | valeurs.isna()).all())
