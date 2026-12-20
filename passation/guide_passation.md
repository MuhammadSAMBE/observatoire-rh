---
title: "Guide de passation : produire le bilan trimestriel"
destinataire: "Second analyste du service Études et Données"
objet: "Procédure pas à pas pour le second analyste du service"
reference: "SED-PAS-2026-01"
---

# Avant de commencer

Le bilan d'un trimestre se produit au début du deuxième mois qui suit sa fin (début novembre pour le troisième trimestre) : les arrêts sont saisis avec retard et les chiffres du dernier mois ne sont stables qu'après un mois. Compter une demi-journée, contrôles compris.

Le poste doit disposer de Docker Desktop, de uv, de Quarto et d'une copie du dépôt. La clé de pseudonymisation figure dans le fichier `.env`, transmis en main propre et jamais par messagerie : sans elle, les pseudonymes changeraient et les séries seraient rompues.

# Étapes

*1. Démarrer la base.* Dans un terminal ouvert à la racine du dépôt :

```
make base
```

La commande rend la main quand PostgreSQL répond. Metabase est accessible sur http://localhost:3000.

*2. Déclarer le trimestre.* Dans `config/parametres.yml`, modifier deux lignes : la fin de période (`periode: fin`, par exemple `"2026-12-31"`) et le bilan trimestriel (`bilans: trimestriel`, par exemple `"2026T4"`). Au premier trimestre, mettre aussi à jour `bilans: annuel`.

*3. Charger l'extraction.* Déposer l'extraction du SIRH dans `donnees/simulees/extraction_sirh/` puis lancer :

```
make bilan-trimestriel
```

Dans le projet de démonstration, l'extraction est produite par la simulation et le dépôt est inutile. La commande enchaîne le chargement et les contrôles qualité, la construction de l'infocentre (`dbt build`), les classeurs, les notes et les tests. Elle s'arrête à la première erreur.

*4. Lire le rapport de qualité.* Ouvrir `livrables/qualite/rapport_qualite.html`. Comparer le nombre d'anomalies par règle à celui du trimestre précédent : une règle qui passe de 10 à 200 cas signale un changement dans l'extraction, pas une dégradation de la saisie. Les règles bloquantes écartent des lignes ; vérifier qu'elles restent sous 1 pour 1 000.

*5. Contrôler les chiffres.* Avant toute diffusion :

- l'effectif moyen du trimestre doit être proche de celui du trimestre précédent (écart de moins de 2 %) ;
- le taux d'absentéisme se compare au même trimestre de l'année précédente, jamais au trimestre précédent (saisonnalité) ;
- un écart de plus d'un point sur un an doit pouvoir s'expliquer par un motif ou une direction ;
- l'onglet Méthodologie mentionne la part des arrêts saisis plus de 15 jours après leur début ; au-delà de 10 %, reporter la diffusion d'une semaine.

*6. Relire la note.* Le texte de `livrables/notes/note_bilan_absenteisme_T*_*.pdf` est rédigé automatiquement à partir des chiffres. Le relire en entier : les phrases sont justes, mais elles ne connaissent pas le contexte (réorganisation, épidémie, mouvement social). Ajouter ce contexte dans la note d'envoi plutôt que dans le PDF.

*7. Mettre à jour le tableau de bord.*

```
make tableau-de-bord
```

Le script remplace l'ancienne collection et régénère les captures. Le nouveau mois apparaît de lui-même dans le filtre « Mois de référence » et devient la valeur par défaut.

*8. Diffuser.* Envoyer le classeur et la note à la DRH, puis aux directions après validation. Archiver les deux fichiers dans le dossier partagé du trimestre.

# Erreurs fréquentes

Tableau : Erreurs fréquentes et solutions

| Message ou symptôme | Cause | Solution |
|---|---|---|
| `connection refused` sur le port 5433 | la base n'est pas démarrée | `make base` |
| `CLE_PSEUDONYMISATION absente` | fichier `.env` manquant ou incomplet | récupérer le fichier auprès du responsable du service |
| un test dbt échoue (`FAIL`) | donnée incohérente dans l'extraction | lire le test en cause dans `dbt/target/run_results.json`, corriger la source ou ajouter une règle de qualité |
| avertissement `coherence_effectifs_paie` | lignes de paie écartées par le contrôle qualité | attendu tant que leur nombre reste faible ; le signaler au service paie |
| `quarto` introuvable | Quarto non installé | installer Quarto depuis quarto.org |
| taux nettement plus bas que prévu | arrêts du dernier mois pas encore saisis | attendre deux semaines et relancer |

Source : service Études et Données, procédure de production du bilan trimestriel.

# À qui s'adresser

Règles de gestion et extraction : service carrière et paie. Accès à la base et sauvegardes : direction des systèmes d'information. Diffusion de données nouvelles ou de petits effectifs : délégué à la protection des données.
