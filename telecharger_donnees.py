"""Télécharge le jeu de données Kaggle « Formula 1 World Championship (1950 - 2024) ».

Source : https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020
Licence : CC0 (domaine public).

Usage :  python telecharger_donnees.py
Les fichiers CSV sont extraits dans data/f1/.
"""

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://www.kaggle.com/api/v1/datasets/download/rohanrao/formula-1-world-championship-1950-2020"
DESTINATION = Path(__file__).parent / "data" / "f1"


def main() -> int:
    print(f"Téléchargement depuis Kaggle…\n  {URL}")
    try:
        with urllib.request.urlopen(URL, timeout=120) as reponse:
            contenu = reponse.read()
    except OSError as e:
        print(f"Échec du téléchargement : {e}\n"
              "Téléchargez le zip à la main depuis la page Kaggle et extrayez-le dans data/f1/.")
        return 1

    try:
        archive = zipfile.ZipFile(io.BytesIO(contenu))
    except zipfile.BadZipFile:
        print("La réponse n'est pas un fichier zip (Kaggle demande peut-être une connexion).")
        return 1

    DESTINATION.mkdir(parents=True, exist_ok=True)
    for nom in archive.namelist():
        # On n'extrait que des CSV, à plat, sans chemin venant de l'archive
        if nom.endswith(".csv") and "/" not in nom and "\\" not in nom:
            (DESTINATION / nom).write_bytes(archive.read(nom))
            print(f"  {nom}")
    print(f"Fichiers extraits dans {DESTINATION}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
