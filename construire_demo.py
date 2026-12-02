"""Construit l'application de démonstration demo/index.html.

Estime le modèle à effets fixes (f1.py), exporte ses résultats en JSON et les insère dans
demo/template.html. La page produite fonctionne sans serveur ni connexion : il suffit de
l'ouvrir dans un navigateur.

Usage :  python construire_demo.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

import f1

RACINE = Path(__file__).parent
MODELE_HTML = RACINE / "demo" / "template.html"
SORTIE = RACINE / "demo" / "index.html"
PERIODES = {"hybride": ("Ère hybride (2014-2024)", lambda d: d[d["year"] >= 2014]),
            "tout": ("Toutes époques (1950-2024)", lambda d: d)}
MIN_COURSES_CLASSEMENT = 50


def arrondi(x: float, n: int = 4) -> float:
    return round(float(x), n)


def statistiques() -> dict:
    results = pd.read_csv(f1.DATA / "results.csv", na_values="\\N")
    races = pd.read_csv(f1.DATA / "races.csv")
    return {"saisons": int(races["year"].nunique()), "grands_prix": len(races),
            "resultats": len(results), "pilotes": int(results["driverId"].nunique())}


def fiabilite(partants: pd.DataFrame) -> list[dict]:
    decennie = partants["year"] // 10 * 10
    t = pd.crosstab(decennie, partants["categorie"], normalize="index") * 100
    return [{"decennie": int(d), "mecanique": arrondi(l["Mécanique"], 1), "arrive": arrondi(l["Arrivé"], 1),
             "accident": arrondi(l["Accident"], 1)} for d, l in t.iterrows()]


def decompositions(perf: pd.DataFrame, modele_tout: f1.ModeleEffetsFixes) -> list[dict]:
    lignes = []
    for ep in f1.EPOQUES + ["Toutes époques"]:
        m = modele_tout if ep == "Toutes époques" else f1.ModeleEffetsFixes().ajuster(perf[perf["epoque"] == ep])
        d = m.decomposition()
        lignes.append({"epoque": ep, "voiture": arrondi(d["Voiture"]), "pilote": arrondi(d["Pilote"]),
                       "covariance": arrondi(d["Bons pilotes dans les bonnes voitures (2 Cov)"]),
                       "hasard": arrondi(d["Hasard et non expliqué"]),
                       "relative": arrondi(d["Part relative de la voiture"]), "pilotes": len(m.effets_pilotes_)})
    return lignes


def export_modele(m: f1.ModeleEffetsFixes, titres: pd.Series) -> dict:
    d = m.donnees_
    classement = m.classement_pilotes(MIN_COURSES_CLASSEMENT).join(titres).fillna({"titres": 0}).head(20)
    titulaires = (d.groupby(["voiture", "pilote"])["score"].mean().map(f1.score_vers_position)
                  .round(1).reset_index())
    return {
        "classement": [{"pilote": p, "places": arrondi(l["effet_pilote"] * 19, 2), "titres": int(l["titres"]),
                        "periode": l["periode"], "courses": int(l["courses"])} for p, l in classement.iterrows()],
        "pilotes": {p: arrondi(e) for p, e in m.effets_pilotes_.items()},
        "voitures": {v: arrondi(e) for v, e in m.effets_voitures_.items()},
        "titulaires": {v: [[r.pilote, float(r.score)] for r in g.itertuples()]
                       for v, g in titulaires.groupby("voiture")},
        "sigma_places": arrondi(m.ecart_type_residus * 19, 2),
        "r2": arrondi(m.r2, 3),
    }


def main() -> int:
    if not MODELE_HTML.exists():
        print(f"Gabarit introuvable : {MODELE_HTML}")
        return 1
    print("Chargement des données et estimation des modèles…")
    partants = f1.charger_partants()
    perf = partants[partants["categorie"].isin(["Arrivé", "Accident"])].reset_index(drop=True)
    titres = f1.champions()
    modeles = {cle: f1.ModeleEffetsFixes().ajuster(filtre(perf)) for cle, (_, filtre) in PERIODES.items()}

    donnees = {
        "stats": statistiques(),
        "fiabilite": fiabilite(partants),
        "decomposition": decompositions(perf, modeles["tout"]),
        "periodes": {cle: {"nom": nom, **export_modele(modeles[cle], titres)} for cle, (nom, _) in PERIODES.items()},
    }
    texte = json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))
    html = MODELE_HTML.read_text(encoding="utf-8")
    if "/*__DONNEES__*/null" not in html:
        print("Marqueur /*__DONNEES__*/null absent du gabarit.")
        return 1
    SORTIE.write_text(html.replace("/*__DONNEES__*/null", texte), encoding="utf-8")
    print(f"Écrit : {SORTIE} ({SORTIE.stat().st_size / 1024:.0f} Ko)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
