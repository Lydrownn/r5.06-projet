"""Chargement des données Parcoursup 2023 et indicateurs d'égalité d'accès.

Fonctions reprises du notebook ``analyse.ipynb`` pour être partagées avec l'application
de démonstration (``app.py``).

Indicateur principal : le ratio de représentation
    R = part d'un profil dans les propositions / part de ce profil dans les candidats
R = 1 : égalité ; R < 1 : profil désavantagé ; R > 1 : profil favorisé.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

DATA = Path(__file__).parent / "fr-esr-parcoursup_2023.csv"
GEOJSON = Path(__file__).parent / "data" / "regions.geojson"

MIN_CANDIDATS = 5  # effectif minimal d'un profil pour calculer R sur une formation

PROFILS = ["G", "T", "P", "B"]
NOMS_PROFILS = {"G": "Bac général", "T": "Bac techno", "P": "Bac pro", "B": "Boursiers"}
ETAPES = {"cand": "Candidats", "clas": "Classés", "prop": "Propositions"}

# Colonnes sélectionnées par position (noms longs ou en double dans le fichier source),
# chacune vérifiée par un extrait de son libellé.
COLONNES = {
    1: ("statut", "Statut de l"),
    3: ("etablissement", "Établissement"),
    6: ("region", "Région de l"),
    7: ("academie", "Académie de l"),
    8: ("commune", "Commune de l"),
    10: ("selectivite", "Sélectivité"),
    11: ("filiere", "Filière de formation très agrégée"),
    14: ("specialite", "Filière de formation détaillée bis"),
    16: ("gps", "Coordonnées GPS"),
    17: ("capacite", "Capacité de l"),
    20: ("cand_total", "Effectif total des candidats en phase principale"),
    22: ("cand_G", "néo bacheliers généraux en phase principale"),
    23: ("cand_BG", "boursiers néo bacheliers généraux en phase principale"),
    24: ("cand_T", "néo bacheliers technologiques en phase principale"),
    25: ("cand_BT", "boursiers néo bacheliers technologiques en phase principale"),
    26: ("cand_P", "néo bacheliers professionnels en phase principale"),
    27: ("cand_BP", "boursiers néo bacheliers professionnels en phase principale"),
    38: ("clas_G", "néo bacheliers généraux classés"),
    39: ("clas_BG", "boursiers néo bacheliers généraux classés"),
    40: ("clas_T", "néo bacheliers technologiques classés"),
    41: ("clas_BT", "boursiers néo bacheliers technologiques classés"),
    42: ("clas_P", "néo bacheliers professionnels classés"),
    43: ("clas_BP", "boursiers néo bacheliers professionnels classés"),
    94: ("prop_G", "terminale générale ayant reçu"),
    95: ("prop_BG", "boursiers en terminale générale ayant reçu"),
    96: ("prop_T", "terminale technologique ayant reçu"),
    97: ("prop_BT", "boursiers en terminale technologique ayant reçu"),
    98: ("prop_P", "terminale professionnelle ayant reçu"),
    99: ("prop_BP", "boursiers en terminale générale professionnelle"),
    54: ("adm_B", "admis boursiers néo bacheliers"),
    55: ("adm_neo", "Effectif des admis néo bacheliers"),
    56: ("adm_G", "admis néo bacheliers généraux"),
    57: ("adm_T", "admis néo bacheliers technologiques"),
    58: ("adm_P", "admis néo bacheliers professionnels"),
    71: ("adm_meme_acad", "issus de la même académie"),
    72: ("adm_meme_acad_idf", "Paris/Créteil/Versailles réunies"),
    112: ("taux_acces", "Taux d"),
}

DROM = {"Guadeloupe", "Martinique", "Guyane", "La Réunion", "Mayotte"}
HORS_ZONE = {"Etranger", "Polynésie française", "Saint-Martin"}


class DonneesInsuffisantes(ValueError):
    """Levée quand une sélection ne contient pas assez de candidats pour un calcul."""


def zone(region: str) -> str:
    """Classe une région en Île-de-France, Province, Outre-mer (DROM) ou Autre."""
    if region == "Île-de-France":
        return "Île-de-France"
    if region in DROM:
        return "Outre-mer (DROM)"
    if region in HORS_ZONE:
        return "Autre"
    return "Province"


def charger_donnees(chemin: Path = DATA) -> pd.DataFrame:
    """Lit le CSV Parcoursup et renvoie un tableau aux colonnes renommées.

    Lève FileNotFoundError si le fichier est absent et ValueError si sa structure
    ne correspond pas au fichier Parcoursup 2023 attendu.
    """
    chemin = Path(chemin)
    if not chemin.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {chemin}. Téléchargez-le depuis data.gouv.fr (voir README)."
        )
    raw = pd.read_csv(chemin, sep=";", encoding="utf-8-sig", low_memory=False)

    for pos, (_, extrait) in COLONNES.items():
        if pos >= raw.shape[1] or extrait not in raw.columns[pos]:
            raise ValueError(f"Colonne {pos} inattendue : ce n'est pas le fichier Parcoursup 2023.")

    df = raw.iloc[:, list(COLONNES)].copy()
    df.columns = [nom for nom, _ in COLONNES.values()]

    comptes = [c for c in df.columns if c.startswith(("cand_", "clas_", "prop_", "adm_"))]
    df[comptes] = df[comptes].fillna(0)

    # Les boursiers sont la somme des trois types de bac
    for etape in ETAPES:
        df[f"{etape}_B"] = df[[f"{etape}_BG", f"{etape}_BT", f"{etape}_BP"]].sum(axis=1)

    df["region"] = df["region"].replace({
        "Ile-de-France": "Île-de-France",
        "Provence Alpes Côte d'Azur": "Provence-Alpes-Côte d'Azur",
    })
    df["zone"] = df["region"].map(zone)

    gps = df["gps"].str.split(",", expand=True)
    df["lat"] = pd.to_numeric(gps[0], errors="coerce")
    df["lon"] = pd.to_numeric(gps[1], errors="coerce")
    return df


def parts(data: pd.DataFrame, etape: str) -> pd.Series:
    """Part (%) de chaque profil à une étape. Les boursiers sont rapportés au total des 3 bacs."""
    eff = data[[f"{etape}_{p}" for p in PROFILS]].sum()
    total = eff[[f"{etape}_G", f"{etape}_T", f"{etape}_P"]].sum()
    if total == 0:
        raise DonneesInsuffisantes(f"Aucun effectif à l'étape « {etape} » pour cette sélection.")
    return pd.Series(eff.values / total * 100, index=PROFILS)


def entonnoir(data: pd.DataFrame) -> pd.DataFrame:
    """Part de chaque profil aux étapes candidats → classés → propositions → admis."""
    t = pd.DataFrame({nom: parts(data, e) for e, nom in ETAPES.items()})
    adm = data[["adm_G", "adm_T", "adm_P", "adm_B"]].sum()
    total_adm = adm[["adm_G", "adm_T", "adm_P"]].sum()
    t["Admis"] = adm.values / total_adm * 100 if total_adm else np.nan
    t.index = [NOMS_PROFILS[p] for p in PROFILS]
    return t


def ratio_R(data: pd.DataFrame) -> pd.Series:
    """Ratio R de chaque profil, calculé sur les effectifs cumulés de la sélection."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = parts(data, "prop") / parts(data, "cand")
    return r.replace([np.inf, -np.inf], np.nan).rename(index=NOMS_PROFILS)


def table_R(data: pd.DataFrame, par: str, min_formations: int = 1) -> pd.DataFrame:
    """R de chaque profil par groupe (filière, région…), avec le nombre de formations."""
    lignes = {}
    for cle, g in data.groupby(par):
        if len(g) < min_formations:
            continue
        try:
            lignes[cle] = ratio_R(g)
        except DonneesInsuffisantes:
            continue
    t = pd.DataFrame(lignes).T
    t["Formations"] = data.groupby(par).size()
    return t.sort_values("Formations", ascending=False)


def test_profil(data: pd.DataFrame, profil: str) -> dict:
    """Test du χ² : le profil reçoit-il autant de propositions que les autres candidats ?

    Tableau 2×2 (profil / autres) × (proposition / pas de proposition).
    Renvoie χ², p-value, V de Cramér et les effectifs utilisés.
    """
    total_c = data[["cand_G", "cand_T", "cand_P"]].sum().sum()
    total_p = data[["prop_G", "prop_T", "prop_P"]].sum().sum()
    c = data[f"cand_{profil}"].sum()
    p = data[f"prop_{profil}"].sum()
    if c < MIN_CANDIDATS or total_c - c < MIN_CANDIDATS:
        raise DonneesInsuffisantes(f"Moins de {MIN_CANDIDATS} candidats pour comparer ce profil.")
    table = np.array([[p, max(c - p, 0)], [total_p - p, max(total_c - c - (total_p - p), 0)]])
    if (table.sum(axis=0) == 0).any():
        raise DonneesInsuffisantes("Aucune proposition dans cette sélection.")
    chi2, pval, _, _ = chi2_contingency(table)
    v = float(np.sqrt(chi2 / table.sum()))
    return {"chi2": float(chi2), "p": float(pval), "v": v, "candidats": int(c), "propositions": int(p)}


def force_effet(v: float) -> str:
    """Lecture conventionnelle du V de Cramér (seuils de Cohen pour un tableau 2×2)."""
    if v < 0.1:
        return "négligeable"
    if v < 0.3:
        return "faible"
    if v < 0.5:
        return "moyen"
    return "fort"


def R_formations(data: pd.DataFrame, profil: str) -> pd.Series:
    """R de chaque formation pour un profil (NaN si moins de MIN_CANDIDATS candidats)."""
    tot_c = data[["cand_G", "cand_T", "cand_P"]].sum(axis=1)
    tot_p = data[["prop_G", "prop_T", "prop_P"]].sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = (data[f"prop_{profil}"] / tot_p) / (data[f"cand_{profil}"] / tot_c)
    return r.where((data[f"cand_{profil}"] >= MIN_CANDIDATS) & (tot_p > 0))
