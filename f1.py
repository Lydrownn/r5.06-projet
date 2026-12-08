"""Données F1 et modèle « pilote + voiture » (régression linéaire à effets fixes).

Utilisé par le notebook ``modele.ipynb`` et par ``construire_demo.py`` (application de démonstration).

Modèle, pour le pilote i au volant de la voiture j (écurie × saison) dans une course :
    score = effet_pilote[i] + effet_voiture[j] + erreur
où score = position finale ramenée entre 0 (dernier) et 1 (vainqueur).
Les deux effets sont identifiables parce que des pilotes changent de voiture : on estime
le modèle sur l'ensemble connexe des pilotes et des voitures reliés par ces changements.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.stats import f as loi_f

DATA = Path(__file__).parent / "data" / "f1"

EPOQUES = ["1950-1969", "1970-1989", "1990-2013", "2014-2024 (hybride)"]

# Classement des statuts d'arrivée (voir analyse.ipynb, section 1)
NON_PARTANT = {"Did not qualify", "Did not prequalify", "Withdrew", "107% Rule", "Not restarted"}
ACCIDENT = {"Accident", "Collision", "Spun off", "Collision damage", "Fatal accident", "Damage",
            "Broken wing", "Front wing", "Stalled"}
AUTRE = {"Disqualified", "Excluded", "Underweight", "Retired", "Not classified", "Physical", "Injury",
         "Injured", "Driver unwell", "Illness", "Eye injury", "Safety concerns", "Safety", "Debris",
         "Driver Seat", "Seat", "Safety belt"}


class DonneesInsuffisantes(ValueError):
    """Levée quand un sous-ensemble ne permet pas d'estimer le modèle."""


# --- Données ------------------------------------------------------------------------------
def categorie(statut: str) -> str:
    """Range un statut d'arrivée dans : Arrivé, Accident, Mécanique, Non-partant ou Autre."""
    if statut == "Finished" or (statut.startswith("+") and statut.endswith(("Lap", "Laps"))):
        return "Arrivé"
    if statut in NON_PARTANT:
        return "Non-partant"
    if statut in ACCIDENT:
        return "Accident"
    if statut in AUTRE:
        return "Autre"
    return "Mécanique"


def epoque(annee: int) -> str:
    if annee < 1970:
        return EPOQUES[0]
    if annee < 1990:
        return EPOQUES[1]
    if annee < 2014:
        return EPOQUES[2]
    return EPOQUES[3]


def _lire(dossier: Path, nom: str) -> pd.DataFrame:
    chemin = dossier / f"{nom}.csv"
    if not chemin.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin}. Lancez `python telecharger_donnees.py`.")
    return pd.read_csv(chemin, na_values="\\N")


def charger_partants(dossier: Path = DATA) -> pd.DataFrame:
    """Une ligne par pilote et par course pour les pilotes ayant pris le départ.

    Ajoute : pilote, écurie, voiture (écurie × saison), catégorie du statut, époque et score
    (1 = vainqueur, 0 = dernier des partants). Les 500 miles d'Indianapolis sont exclus.
    """
    dossier = Path(dossier)
    results, races, drivers, constructors, status = (
        _lire(dossier, n) for n in ["results", "races", "drivers", "constructors", "status"])
    status["categorie"] = status["status"].map(categorie)

    df = (results
          .merge(races[["raceId", "year", "round", "name"]], on="raceId")
          .merge(drivers[["driverId", "forename", "surname"]], on="driverId")
          .merge(constructors[["constructorId", "name"]].rename(columns={"name": "ecurie"}), on="constructorId")
          .merge(status[["statusId", "status", "categorie"]], on="statusId", how="left"))
    df["pilote"] = df["forename"] + " " + df["surname"]
    df["voiture"] = df["ecurie"] + " " + df["year"].astype(str)
    df = df[~df["name"].str.contains("Indianapolis 500") & (df["categorie"] != "Non-partant")].copy()

    df["rang"] = df.groupby("raceId")["positionOrder"].rank(method="first")
    df["n_partants"] = df.groupby("raceId")["raceId"].transform("size")
    df["score"] = 1 - (df["rang"] - 1) / (df["n_partants"] - 1)
    df["epoque"] = df["year"].map(epoque)
    return df


def charger_performance(dossier: Path = DATA) -> pd.DataFrame:
    """Échantillon de performance : arrivés et accidents (abandons mécaniques exclus)."""
    p = charger_partants(dossier)
    return p[p["categorie"].isin(["Arrivé", "Accident"])].reset_index(drop=True)


def champions(dossier: Path = DATA) -> pd.Series:
    """Nombre de titres de champion du monde par pilote (classement après la dernière course)."""
    races, standings, drivers = (_lire(Path(dossier), n) for n in ["races", "driver_standings", "drivers"])
    derniere = races.loc[races.groupby("year")["round"].idxmax(), ["raceId", "year"]]
    finale = standings.merge(derniere, on="raceId")
    titres = finale[finale["position"] == 1].merge(drivers, on="driverId")
    return (titres["forename"] + " " + titres["surname"]).value_counts().rename("titres")


# --- Modèle -------------------------------------------------------------------------------
def filtrer_connexe(data: pd.DataFrame, min_courses_pilote: int = 20,
                    min_courses_voiture: int = 5) -> pd.DataFrame:
    """Garde les pilotes et voitures assez observés, puis le plus grand ensemble connexe.

    Deux pilotes sont reliés s'ils ont conduit la même voiture ; une voiture est reliée à
    ses pilotes. Hors de l'ensemble connexe, les effets pilote et voiture ne sont pas séparables.
    """
    d = data
    while True:  # les deux filtres interagissent : on les répète jusqu'à stabilité
        n = len(d)
        d = d[d.groupby("pilote")["score"].transform("size") >= min_courses_pilote]
        d = d[d.groupby("voiture")["score"].transform("size") >= min_courses_voiture]
        if len(d) == n:
            break
    if d.empty:
        raise DonneesInsuffisantes("Aucun pilote ne remplit les seuils de courses.")

    pil = d["pilote"].astype("category")
    voi = d["voiture"].astype("category")
    n_p, n_v = len(pil.cat.categories), len(voi.cat.categories)
    lien = sparse.coo_matrix((np.ones(len(d)), (pil.cat.codes.to_numpy(np.int64), n_p + voi.cat.codes.to_numpy(np.int64))),
                             shape=(n_p + n_v, n_p + n_v))
    _, composante = connected_components(lien, directed=False)
    principale = np.bincount(composante).argmax()
    garde_pilote = set(pil.cat.categories[composante[:n_p] == principale])
    return d[d["pilote"].isin(garde_pilote)].reset_index(drop=True)


@dataclass
class ModeleEffetsFixes:
    """Régression linéaire score ~ effet pilote + effet voiture, estimée par moindres carrés.

    Les effets pilotes sont centrés (moyenne nulle sur les pilotes) : un effet de +0,10
    signifie un score supérieur de 0,10 à celui d'un pilote moyen dans la même voiture,
    soit environ 2 places sur une grille de 20.
    """

    min_courses_pilote: int = 20
    min_courses_voiture: int = 5

    def ajuster(self, data: pd.DataFrame) -> "ModeleEffetsFixes":
        d = filtrer_connexe(data, self.min_courses_pilote, self.min_courses_voiture)
        pil = d["pilote"].astype("category")
        voi = d["voiture"].astype("category")
        pilotes, voitures = pil.cat.categories, voi.cat.categories
        n, n_p, n_v = len(d), len(pilotes), len(voitures)
        if n_p < 2:
            raise DonneesInsuffisantes("Il faut au moins deux pilotes reliés pour séparer les effets.")

        # Matrice de plan creuse : une indicatrice par voiture, une par pilote sauf le premier
        # (référence, sinon les colonnes seraient colinéaires).
        lignes = np.arange(n)
        X_v = sparse.csr_matrix((np.ones(n), (lignes, voi.cat.codes.to_numpy(np.int64))), shape=(n, n_v))
        X_p = sparse.csr_matrix((np.ones(n), (lignes, pil.cat.codes.to_numpy(np.int64))), shape=(n, n_p))[:, 1:]
        X = sparse.hstack([X_v, X_p]).tocsr()
        y = d["score"].to_numpy()

        # Équations normales (X'X est de taille raisonnable : quelques milliers de colonnes)
        beta = np.linalg.solve((X.T @ X).toarray(), X.T @ y)
        eff_v = beta[:n_v]
        eff_p = np.concatenate([[0.0], beta[n_v:]])
        decal = eff_p.mean()  # centrage des effets pilotes, compensé sur les voitures
        eff_p, eff_v = eff_p - decal, eff_v + decal

        self.donnees_ = d
        self.effets_pilotes_ = pd.Series(eff_p, index=pilotes, name="effet_pilote")
        self.effets_voitures_ = pd.Series(eff_v, index=voitures, name="effet_voiture")
        self.part_pilote_ = self.effets_pilotes_.reindex(d["pilote"]).to_numpy()
        self.part_voiture_ = self.effets_voitures_.reindex(d["voiture"]).to_numpy()
        self.residus_ = y - self.part_pilote_ - self.part_voiture_
        self.n_, self.k_ = n, n_v + n_p - 1
        self.sc_residus_ = float((self.residus_ ** 2).sum())
        self.sc_total_ = float(((y - y.mean()) ** 2).sum())
        self.courses_pilote_ = d.groupby("pilote").size()
        self.courses_voiture_ = d.groupby("voiture").size()
        return self

    # --- Qualité de l'ajustement --------------------------------------------------------
    @property
    def r2(self) -> float:
        return 1 - self.sc_residus_ / self.sc_total_

    @property
    def r2_ajuste(self) -> float:
        return 1 - (self.sc_residus_ / (self.n_ - self.k_)) / (self.sc_total_ / (self.n_ - 1))

    @property
    def ecart_type_residus(self) -> float:
        return float(np.sqrt(self.sc_residus_ / (self.n_ - self.k_)))

    def test_effet_pilote(self) -> dict:
        """Test F emboîté : le modèle voiture + pilote fait-il mieux que le modèle voiture seule ?"""
        d = self.donnees_
        moy_voiture = d.groupby("voiture")["score"].transform("mean")
        sc_voiture = float(((d["score"] - moy_voiture) ** 2).sum())
        ddl1 = self.k_ - d["voiture"].nunique()
        ddl2 = self.n_ - self.k_
        F = ((sc_voiture - self.sc_residus_) / ddl1) / (self.sc_residus_ / ddl2)
        return {"F": F, "ddl1": ddl1, "ddl2": ddl2, "p": float(loi_f.sf(F, ddl1, ddl2)),
                "r2_voiture_seule": 1 - sc_voiture / self.sc_total_, "r2_complet": self.r2}

    def decomposition(self) -> pd.Series:
        """Décomposition de la variance du score : Var(y) = Var(P) + Var(V) + 2 Cov(P, V) + Var(e).

        Renvoie la part (entre 0 et 1) de chaque terme, et la part relative de la voiture parmi
        les deux effets : Var(V) / (Var(V) + Var(P)).
        """
        var_y = self.donnees_["score"].var(ddof=0)
        vp, vv = self.part_pilote_.var(), self.part_voiture_.var()
        cov = np.cov(self.part_pilote_, self.part_voiture_, ddof=0)[0, 1]
        return pd.Series({
            "Voiture": vv / var_y,
            "Pilote": vp / var_y,
            "Bons pilotes dans les bonnes voitures (2 Cov)": 2 * cov / var_y,
            "Hasard et non expliqué": self.residus_.var() / var_y,
            "Part relative de la voiture": vv / (vv + vp),
        })

    # --- Prédiction ---------------------------------------------------------------------
    def predire(self, pilote: str, voiture: str) -> float:
        """Score attendu (borné entre 0 et 1) du pilote au volant de la voiture."""
        if pilote not in self.effets_pilotes_.index:
            raise KeyError(f"Pilote hors du modèle : {pilote}")
        if voiture not in self.effets_voitures_.index:
            raise KeyError(f"Voiture hors du modèle : {voiture}")
        return float(np.clip(self.effets_pilotes_[pilote] + self.effets_voitures_[voiture], 0, 1))

    def classement_pilotes(self, min_courses: int | None = None) -> pd.DataFrame:
        """Pilotes classés par effet pilote décroissant, avec leur nombre de courses."""
        t = pd.DataFrame({"effet_pilote": self.effets_pilotes_, "courses": self.courses_pilote_})
        t["periode"] = self.donnees_.groupby("pilote")["year"].agg(lambda a: f"{a.min()}-{a.max()}")
        if min_courses:
            t = t[t["courses"] >= min_courses]
        return t.sort_values("effet_pilote", ascending=False)


def score_vers_position(score: float, n_partants: int = 20) -> float:
    """Convertit un score (1 = vainqueur, 0 = dernier) en position sur une grille de n partants."""
    return 1 + (1 - score) * (n_partants - 1)
