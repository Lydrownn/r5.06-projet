"""Construit l'application de démonstration demo/index.html.

Estime le modèle à effets fixes (f1.py), exporte ses résultats en JSON et les insère dans
demo/template.html. La page produite fonctionne sans serveur ni connexion : il suffit de
l'ouvrir dans un navigateur.

Usage :  python construire_demo.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import f1

RACINE = Path(__file__).parent
# Deux modèles exportés : l'ère hybride (pilotes et voitures les plus comparables) et toute l'histoire
MODELE_HTML = RACINE / "demo" / "template.html"
SORTIE = RACINE / "demo" / "index.html"
PERIODES = {"hybride": ("Ère hybride (2014-2024)", lambda d: d[d["year"] >= 2014]),
            "tout": ("Toutes époques (1950-2024)", lambda d: d)}
MIN_COURSES_CLASSEMENT = 50  # en dessous, l'effet pilote est trop incertain pour être classé


def arrondi(x: float, n: int = 4) -> float:
    return round(float(x), n) + 0.0  # + 0.0 transforme -0.0 en 0.0


def statistiques() -> dict:
    """Chiffres clés du jeu de données brut, pour l'écran d'accueil."""
    results = pd.read_csv(f1.DATA / "results.csv", na_values="\\N")
    races = pd.read_csv(f1.DATA / "races.csv")
    return {"saisons": int(races["year"].nunique()), "grands_prix": len(races),
            "resultats": len(results), "pilotes": int(results["driverId"].nunique())}


def fiabilite(partants: pd.DataFrame) -> list[dict]:
    """Issue des départs par décennie (%) : arrivés, pannes mécaniques, accidents."""
    decennie = partants["year"] // 10 * 10
    t = pd.crosstab(decennie, partants["categorie"], normalize="index") * 100
    return [{"decennie": int(d), "mecanique": arrondi(l["Mécanique"], 1), "arrive": arrondi(l["Arrivé"], 1),
             "accident": arrondi(l["Accident"], 1)} for d, l in t.iterrows()]


def decompositions(perf: pd.DataFrame, modele_tout: f1.ModeleEffetsFixes) -> list[dict]:
    """Décomposition de la variance (voiture, pilote, covariance, hasard) pour chaque époque."""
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
    """Effets estimés d'un modèle, convertis pour le simulateur et le classement.

    Les effets sont exprimés en score (0 à 1) ; multipliés par 19, ils donnent des places
    sur une grille de 20.
    """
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


def methode(partants: pd.DataFrame, perf: pd.DataFrame, m: f1.ModeleEffetsFixes) -> dict:
    """Chiffres de l'écran « La méthode » : chaque étape du nettoyage et la taille du modèle."""
    brut = len(pd.read_csv(f1.DATA / "results.csv", na_values="\\N"))
    cat = partants["categorie"].value_counts()
    return {
        # Entonnoir : du fichier brut à l'échantillon d'estimation
        "entonnoir": [
            {"etape": "Résultats bruts (results.csv)", "n": brut},
            {"etape": "Pilotes au départ, hors Indianapolis 500", "n": len(partants)},
            {"etape": "Sans les pannes mécaniques ni les abandons divers", "n": len(perf)},
            {"etape": "Pilotes ≥ 20 courses, voitures ≥ 5 résultats, réseau connexe", "n": m.n_},
        ],
        "mecanique": int(cat.get("Mécanique", 0)), "autre": int(cat.get("Autre", 0)),
        "pilotes": len(m.effets_pilotes_), "voitures": len(m.effets_voitures_), "parametres": m.k_,
    }


def validation(perf: pd.DataFrame, m: f1.ModeleEffetsFixes, titres: pd.Series) -> dict:
    """Chiffres de l'écran « Peut-on lui faire confiance ? ».

    Reprend la validation hors échantillon de modele.ipynb (section 7) : 20 % des courses mises
    de côté (graine 0), modèle estimé sur le reste, puis comparaison de trois prédictions.
    """
    rng = np.random.default_rng(0)
    toutes = perf["raceId"].unique()
    test_ids = set(rng.choice(toutes, size=len(toutes) // 5, replace=False))
    appr, test = perf[~perf["raceId"].isin(test_ids)], perf[perf["raceId"].isin(test_ids)]
    m_appr = f1.ModeleEffetsFixes().ajuster(appr)
    d = m_appr.donnees_
    # On ne prédit que les courses dont le pilote et la voiture sont connus du modèle
    t = test[test["pilote"].isin(m_appr.effets_pilotes_.index) & test["voiture"].isin(m_appr.effets_voitures_.index)]
    predictions = {
        "Aucun modèle (moyenne générale)": np.full(len(t), d["score"].mean()),
        "Voiture seule": d.groupby("voiture")["score"].mean().reindex(t["voiture"]).to_numpy(),
        "Voiture + pilote (notre modèle)": (m_appr.effets_pilotes_.reindex(t["pilote"]).to_numpy()
                                           + m_appr.effets_voitures_.reindex(t["voiture"]).to_numpy()).clip(0, 1),
    }
    y = t["score"].to_numpy()
    modeles = [{"nom": nom, "erreur_places": arrondi(np.abs(y - p).mean() * 19, 2),
                "r2": arrondi(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum(), 3)}
               for nom, p in predictions.items()]
    test_f = m.test_effet_pilote()
    # Validation externe : le modèle ignore les titres, l'effet pilote doit pourtant y être lié
    c = m.classement_pilotes(MIN_COURSES_CLASSEMENT).join(titres).fillna({"titres": 0})
    rho = spearmanr(c["effet_pilote"], c["titres"]).statistic
    return {"modeles": modeles, "n_test": len(t),
            "r2": arrondi(m.r2, 3), "r2_ajuste": arrondi(m.r2_ajuste, 3),
            "r2_voiture_seule": arrondi(test_f["r2_voiture_seule"], 3),
            "F": arrondi(test_f["F"], 2), "ddl1": test_f["ddl1"], "ddl2": test_f["ddl2"],
            "p_exposant": int(np.floor(np.log10(test_f["p"]))),
            "sigma_places": arrondi(m.ecart_type_residus * 19, 2),
            "rho_titres": arrondi(rho, 2),
            "places_champions": arrondi(c.loc[c["titres"] > 0, "effet_pilote"].mean() * 19, 1),
            "places_autres": arrondi(c.loc[c["titres"] == 0, "effet_pilote"].mean() * 19, 1)}


def robustesse(perf: pd.DataFrame) -> dict:
    """Chiffres des encadrés de calcul : sensibilité aux choix et fiabilité des effets pilotes.

    Reprend modele.ipynb, sections 6.1 et 6.2.
    """
    def part(data, **seuils):
        return arrondi(f1.ModeleEffetsFixes(**seuils).ajuster(data).decomposition()["Part relative de la voiture"], 3)
    variantes = [
        {"nom": "Seuil pilote : 10 courses", "relative": part(perf, min_courses_pilote=10)},
        {"nom": "Seuil pilote : 40 courses", "relative": part(perf, min_courses_pilote=40)},
        {"nom": "Depuis 1990 seulement", "relative": part(perf[perf["year"] >= 1990])},
        {"nom": "Sans les accidents", "relative": part(perf[perf["categorie"] == "Arrivé"])},
    ]
    # Fiabilité : le modèle estimé sur les courses paires puis impaires donne-t-il les mêmes effets pilotes ?
    pair = f1.ModeleEffetsFixes().ajuster(perf[perf["round"] % 2 == 0]).effets_pilotes_
    impair = f1.ModeleEffetsFixes().ajuster(perf[perf["round"] % 2 == 1]).effets_pilotes_
    communs = pair.index.intersection(impair.index)
    r = float(np.corrcoef(pair[communs], impair[communs])[0, 1])
    return {"variantes": variantes, "r_moities": arrondi(r, 2), "spearman_brown": arrondi(2 * r / (1 + r), 2),
            "pilotes_moities": len(communs)}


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
        "methode": methode(partants, perf, modeles["tout"]),
        "validation": validation(perf, modeles["tout"], titres),
        "robustesse": robustesse(perf),
        "periodes": {cle: {"nom": nom, **export_modele(modeles[cle], titres)} for cle, (nom, _) in PERIODES.items()},
    }
    # Le gabarit contient le marqueur /*__DONNEES__*/null : on le remplace par les résultats en JSON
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
