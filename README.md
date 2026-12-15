# r5.06-projet : Formule 1, le pilote ou la voiture ?

## Jeu de données

**« Formula 1 World Championship (1950 - 2024) »**, Kaggle :
https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020

- Licence **CC0 (domaine public)**, dernière mise à jour le 29 janvier 2025.
- Données issues de l'API Ergast, la base historique de référence des résultats de F1.
- **75 saisons (1950 à 2024), 1 125 Grands Prix, 26 759 résultats de course, 861 pilotes, 211 écuries.**
- 14 fichiers CSV reliés par des identifiants (`raceId`, `driverId`, `constructorId`…), comme une base relationnelle.

### Fichiers utilisés

| Fichier | Lignes | Rôle dans le projet |
|---|---|---|
| `results.csv` | 26 759 | **Table centrale** : une ligne par pilote et par course (pilote, écurie, position sur la grille, position finale, points, statut) |
| `races.csv` | 1 125 | Saison, manche et circuit de chaque course |
| `drivers.csv` | 861 | Nom, nationalité, date de naissance des pilotes |
| `constructors.csv` | 212 | Nom et nationalité des écuries |
| `status.csv` | 139 | Raison de l'arrivée ou de l'abandon (`Finished`, `Accident`, `Engine`, `Gearbox`…) : sert à séparer les abandons mécaniques (voiture) des accidents (pilote) |
| `qualifying.csv` | 10 494 | Classement des qualifications (depuis 1994) : comparaison entre coéquipiers à voiture identique |

Les autres fichiers (classements, arrêts aux stands, sprints, circuits) sont conservés dans `data/f1/` mais ne sont pas indispensables. `lap_times.csv` (17 Mo) n'est pas versionné : on peut le récupérer avec `telecharger_donnees.py`.

## Problématique

> **Dans le résultat d'un pilote de Formule 1, quelle part revient au pilote et quelle part revient à la voiture ? Cette part a-t-elle évolué entre les années 1950 et l'ère hybride ?**

Les supporters répètent qu'« un champion gagne dans n'importe quelle voiture ». Les données permettent de mettre ce cliché à l'épreuve. On ne peut pas observer le même pilote dans deux voitures au même moment, mais deux mécanismes permettent de séparer les effets :
- **les coéquipiers** conduisent la même voiture : l'écart entre eux mesure la différence entre les pilotes ;
- **les transferts** : la plupart des pilotes changent d'écurie au cours de leur carrière (397 des 686 pilotes ayant pris un départ sont passés par au moins deux écuries). Leurs résultats avant et après un transfert permettent de comparer les voitures.

### Sous-questions
1. Quelle part des écarts de résultats s'explique par l'écurie (la voiture d'une saison), et quelle part par le pilote ?
2. Cette part a-t-elle évolué selon les époques (années 1950-1970, 1980-2000, ère hybride depuis 2014) ?
3. Quels pilotes sont les meilleurs **une fois l'effet de la voiture retiré** ? Le classement diffère-t-il du palmarès officiel ?
4. La fiabilité joue-t-elle un rôle ? Quelle part des abandons vient de la mécanique (voiture) et quelle part des accidents (pilote) ?

### Périmètre
- On étudie la performance par la **position finale** (ou un score dérivé, comparable entre époques), plutôt que les points : le barème des points a changé plusieurs fois depuis 1950.
- Une « voiture » est définie comme le couple **écurie × saison** : une Ferrari de 2004 et une Ferrari de 2020 sont deux voitures différentes.
- Les abandons mécaniques sont traités à part, car ils ne disent rien du pilote.
- On exclut les pilotes et les écuries avec trop peu de courses pour que leur effet soit estimé de façon fiable (seuil à fixer).

### Premiers constats (analyse exploratoire, `analyse.ipynb`)
Score de course : position finale ramenée entre 0 (dernier) et 1 (vainqueur). Les abandons mécaniques et les 500 miles d'Indianapolis sont exclus.

| Époque | Corrélation entre coéquipiers | Part de la variance expliquée par la voiture (ε²) | Abandons mécaniques |
|---|---|---|---|
| 1950-1969 | 0,15 | 12 % | ~40 % des départs |
| 1970-1989 | 0,22 | 17 % | 33 à 40 % |
| 1990-2013 | 0,33 | 35 % | 19 à 31 % |
| 2014-2024 (hybride) | 0,55 | 51 % | 6 à 11 % |
| Toutes époques | 0,39 | 34 % | |

- **La voiture pèse de plus en plus**, mais une partie de cette hausse vient de la **baisse du hasard** (pannes, plateaux instables) : le modèle devra en tenir compte.
- Connaître le pilote en plus de la voiture n'ajoute que quelques points de variance expliquée (37 % contre 34 %). Les deux facteurs se recouvrent presque entièrement, d'où le besoin du modèle à effets fixes.
- En qualification (2003-2024), Verstappen bat son coéquipier dans 78 % des cas, Russell dans 75 %, Alonso dans 73 %.
- Les saisons les plus dominées par une écurie : Red Bull 2023 (95 % des victoires), McLaren 1988 (94 %), Mercedes 2016 (90 %).

## Modèle (`modele.ipynb`, `f1.py`)

**Régression linéaire à effets fixes**, estimée par moindres carrés :

`score = effet pilote + effet voiture (écurie × saison) + erreur`

- Les deux effets sont séparables grâce aux **changements d'écurie** et aux **coéquipiers**. On estime le modèle sur la plus grande partie connexe du réseau pilotes–voitures. Seuils : au moins 20 courses par pilote et 5 résultats par voiture, soit 190 pilotes, 700 voitures et 15 196 résultats sur 1950-2024.
- **Décomposition de la variance :** Var(score) = Var(pilote) + Var(voiture) + 2 Cov + Var(résidu). La **part relative de la voiture**, Var(voiture) / (Var(voiture) + Var(pilote)), répond à la question une fois le hasard retiré.
- **Hypothèses :** effets additifs, niveau du pilote constant sur sa carrière, même voiture pour les deux coéquipiers, erreurs indépendantes.

### Résultats

| Époque | Voiture | Pilote | 2 Cov | Hasard | **Part relative de la voiture** |
|---|---|---|---|---|---|
| 1950-1969 | 23 % | 17 % | −10 % | 71 % | **58 %** |
| 1970-1989 | 20 % | 8 % | −4 % | 76 % | **72 %** |
| 1990-2013 | 26 % | 10 % | 1 % | 63 % | **73 %** |
| 2014-2024 (hybride) | 39 % | 8 % | 5 % | 47 % | **83 %** |
| Toutes époques | 32 % | 9 % | −1 % | 60 % | **79 %** |

- **La voiture compte environ 4 fois plus que le pilote** (79 % contre 21 %), et sa part augmente avec le temps.
- **Le pilote compte quand même.** Le test F emboîté rejette le modèle « voiture seule » (F(189, 14 307) = 3,2, p ≈ 10⁻⁴⁴). Les meilleurs pilotes gagnent 2 à 4 places par rapport à un pilote moyen dans la même voiture.
- **Classement « pilote seul »**, toutes époques, au moins 50 courses : Verstappen (+3,8 places), Fittipaldi, Stewart, Norris, Leclerc, de Angelis, Alonso… Les champions du monde ont en moyenne +1,5 place, contre +0,1 pour les autres (ρ de Spearman avec le nombre de titres : 0,43).
- **Validation hors échantillon** sur 20 % de courses mises de côté : erreur moyenne de 3,46 places, contre 4,65 sans modèle et 3,51 avec la voiture seule. R² de 30 % sur ces courses, contre 40 % en estimation : léger sur-ajustement.
- **Robustesse :** la part relative de la voiture reste entre 77 et 79 % avec d'autres seuils ou depuis 1990 seulement, et monte à 87 % sans les accidents. Le bootstrap (200 tirages, ère hybride) montre que Verstappen se détache nettement, mais que les pilotes suivants sont statistiquement indiscernables.

### Démonstration (`demo/index.html`)
**« Et si… ? »** : Verstappen dans la Williams de 2024 finirait en moyenne vers la **12e place** (les pilotes Williams réels : 13,6e et 17,1e). Alonso dans la Red Bull de 2023 serait 4e environ, contre 2e pour Verstappen.

### Limites
- **Biais de faible mobilité :** quand peu de pilotes changent d'écurie, les effets sont mal séparés et la covariance est sous-estimée. C'est probablement le cas avant 1970, avec seulement 25 pilotes dans le modèle de l'époque.
- Les effets sont **relatifs** : un pilote n'est comparé qu'à ceux à qui il est relié par une chaîne de coéquipiers. Les comparaisons entre époques éloignées restent fragiles.
- **Effet pilote constant :** le modèle ignore la progression et le déclin des pilotes au fil de leur carrière.
- Les consignes d'équipe et les différences de matériel entre coéquipiers sont attribuées au pilote.
- Le score est borné entre 0 et 1, alors que le modèle est linéaire : les extrêmes sont mal prédits.
- Les effets des pilotes à peu de courses sont bruités : la corrélation entre deux moitiés de carrière n'est que de 0,3.
- **Pistes d'amélioration :** un effet pilote par période, une régression pénalisée ou à effets aléatoires, un modèle sur les temps de qualification, les saisons 2025-2026 (base F1DB).

## Oral

**Format :** 15 minutes à 3 (environ 5 min chacun), tout le monde parle. Démonstration en direct avec des entrées test obligatoire. Le support peut être interactif ou ludique.

Le seul support est la démo `demo/index.html` (pas de slides). Le texte de chaque orateur, écran par écran, et les questions probables du jury sont dans [`oral/deroule.md`](oral/deroule.md).

| Temps | Qui | Écrans | Interaction |
|---|---|---|---|
| 0–5 min | Orateur 1 | 01 Accueil, 02 Sondage, 03 La méthode | **Sondage** : la salle estime la part de la voiture |
| 5–10 min | Orateur 2 | 04 Le hasard recule, 05 Qui est le meilleur ?, 06 Confiance | **Pronostic** du n°1 une fois la voiture retirée |
| 10–15 min | Orateur 3 | 07 Et si… ?, 08 Verdict | **Simulateur** et tirage au hasard (« Surprends-moi ») |

### Reste à faire
1. ~~Analyse exploratoire~~ : fait (`analyse.ipynb`).
2. ~~Modèle~~ : fait (`modele.ipynb`).
3. ~~Appli de démo~~ : faite (`demo/index.html`, huit écrans qui servent de support de présentation).
4. ~~Rapport~~ : fait (`rapport/rapport.md`, version en ligne exportable en PDF ou Word).
5. ~~Support et script~~ : la démo sert de support, script dans `oral/deroule.md`.
6. **Répétition chronométrée** à trois.

## Exécution

Prérequis : Python 3.11 ou plus.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python telecharger_donnees.py   # seulement si data/f1/ est vide ou pour mettre à jour
jupyter notebook projet_f1.ipynb  # notebook unique : analyse exploratoire puis modèle
python construire_demo.py        # régénère demo/index.html à partir du modèle
```

Pour la démo, ouvrir `demo/index.html` dans un navigateur : aucune installation ni connexion n'est nécessaire. On passe d'une étape à l'autre avec les flèches ← → du clavier.

### Application de démonstration
Huit écrans plein écran, dans l'ordre de l'oral :
1. **Accueil** : la question et les chiffres du jeu de données.
2. **Sondage** : la salle estime la part de la voiture avec le curseur, puis on révèle la réponse du modèle (79 %) et le détail par époque.
3. **La méthode** : l'entonnoir de nettoyage (26 759 → 15 196 résultats, avec la raison de chaque retrait), la formule du modèle et les trois raisons de ce choix.
4. **Le hasard recule** : la courbe des pannes mécaniques se trace, de 40 % à 6 % des départs.
5. **Qui est le meilleur ?** : la salle choisit son pronostic, puis le classement « pilote seul » s'affiche barre par barre.
6. **Confiance** : la comparaison de trois modèles sur des courses jamais vues, le R², le test F, l'incertitude d'une course et le contrôle par les titres.
7. **Et si… ?** : on choisit un pilote et une voiture. Le marqueur glisse vers la position prédite, avec sa bande d'incertitude, face aux pilotes réels. Le bouton « Surprends-moi » tire un scénario au hasard.
8. **Verdict** : la réponse (79 % / 21 %), la décision, les limites et les pistes d'amélioration.

Sous chaque graphique, un encadré **« Sous le capot »** détaille les calculs (formules, filtres, tests) et la fonction du code qui les réalise. Dans le simulateur, le calcul est refait en direct pour le scénario affiché. L'en-tête suit la progression écran par écran. Le bouton soleil / lune (ou la touche T) bascule entre le thème sombre Gray 100 et le thème clair White de Carbon ; le choix est mémorisé.

Tous les chiffres sont calculés par `construire_demo.py` à partir du modèle : aucun n'est saisi à la main.

Le design reprend l'IBM Carbon Design System : thème sombre Gray 100, palette catégorielle du thème sombre, styles typographiques « expressive » (grands titres en IBM Plex Sans Light), grille 2x tracée en fond, et durées et courbes de [Carbon Motion](https://carbondesignsystem.com/elements/motion/overview/). Les animations sont désactivées si le système demande de réduire les mouvements.

### Contenu du dépôt
- `data/f1/` : CSV du jeu de données Kaggle (sauf `lap_times.csv`).
- `projet_f1.ipynb` : **notebook unique à lire et à envoyer** (partie 1 : analyse, partie 2 : modèle). `analyse.ipynb` et `modele.ipynb` en sont les deux moitiés.
- `analyse.ipynb` : analyse exploratoire (statuts d'arrivée, domination des écuries, coéquipiers, décomposition de la variance, duels en qualification, transferts, fiabilité).
- `f1.py` : chargement des données et modèle à effets fixes (estimation, tests, décomposition, prédiction).
- `modele.ipynb` : le modèle (estimation, test F, décomposition par époque, classement des pilotes, robustesse, bootstrap, validation hors échantillon, « Et si… ? »).
- `construire_demo.py` : estime les modèles et génère `demo/index.html` à partir du gabarit `demo/template.html`.
- `demo/` : application de démonstration autonome (HTML, CSS et JavaScript, sans dépendance).
- `rapport/` : rapport écrit (`rapport.md`) et ses figures.
- `carbon.py` : couleurs et style des graphiques (IBM Carbon Design System).
- `assets/fonts/` : police IBM Plex Sans (licence OFL) utilisée par les graphiques.
- `telecharger_donnees.py` : télécharge et extrait le jeu de données depuis Kaggle.
- `.streamlit/config.toml` : thème du prototype Streamlit de l'ancien sujet (archive).
- `archive/parcoursup/` : **ancien sujet abandonné** (Parcoursup 2023 : notebook, prototype d'appli, README d'origine), gardé pour mémoire.
- `requirements.txt` : dépendances Python.
