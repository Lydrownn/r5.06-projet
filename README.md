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

## Méthodologie envisagée

- **Analyse exploratoire :** domination des écuries par saison, écarts entre coéquipiers, carrières de pilotes passés par plusieurs écuries, part des abandons mécaniques au fil du temps.
- **Régression linéaire à effets fixes (modèle principal) :** `performance = effet pilote + effet voiture (écurie × saison) + erreur`. Les transferts entre écuries rendent les deux effets identifiables.
- **Décomposition de la variance (ANOVA) :** part de la variance des résultats expliquée par la voiture, par le pilote, et résidu (chance, incidents de course). Calcul global, puis par époque.
- **Comparaison entre coéquipiers :** tests appariés (test de Student ou de Wilcoxon) sur les écarts en qualification et en course.
- **Validation :** confronter le classement « pilote seul » au palmarès (titres, victoires), et comparer les ordres de grandeur à la littérature : Bell et al. (2016) ont mené une analyse comparable et conclu que l'écurie pèse beaucoup plus que le pilote. Les chiffres de cet article restent à vérifier.

### Démonstration prévue
**« Et si… ? »** : on choisit un pilote et une voiture, par exemple Verstappen dans la Williams de 2024 ou Alonso dans la Red Bull de 2023. Le modèle combine l'effet du pilote et l'effet de la voiture pour prédire la position moyenne, puis la compare aux résultats réels des deux.

### Limites connues
- Les effets sont **relatifs** : un pilote n'est comparé qu'aux pilotes avec qui il a couru, directement ou par une chaîne de coéquipiers. Les comparaisons entre époques éloignées restent fragiles.
- Les pilotes qui ne changent jamais d'écurie, ou peu, ont des effets mal séparés de ceux de leur voiture.
- Une écurie peut favoriser un de ses deux pilotes (stratégie, matériel) : la voiture n'est alors pas tout à fait « la même ».
- La position finale dépend aussi de la chance (accidents, voiture de sécurité, météo), qui reste dans le résidu.

## Oral

**Format :** 15 minutes à 3 (environ 5 min chacun), tout le monde parle. Démonstration en direct avec des entrées test obligatoire. Le support peut être interactif ou ludique.

| Temps | Qui | Contenu | Interaction |
|---|---|---|---|
| 0–5 min | Personne 1 | Accroche (« un champion gagne-t-il dans n'importe quelle voiture ? »), problématique, données, premiers constats | **Sondage** : la salle estime la part de la voiture en %, on garde sa réponse pour la fin |
| 5–10 min | Personne 2 | Modèle à effets fixes, décomposition de la variance, évolution par époque, classement « pilote seul » | **« Qui est le vrai meilleur ? »** : la salle devine le n°1 une fois la voiture retirée |
| 10–15 min | Personne 3 | Démo « Et si… ? », limites, conclusion, retour au sondage du début | **Simulateur** : la salle choisit le pilote et la voiture |

### Reste à faire
1. ~~Analyse exploratoire~~ : fait (`analyse.ipynb`).
2. **Modèle** : régression à effets fixes, décomposition de la variance, comparaison entre coéquipiers.
3. **Appli de démo** « Et si… ? » : on réutilise le squelette Streamlit et le thème Carbon du prototype Parcoursup.
4. **Rapport** : introduction, analyse des données, méthodologie, résultats, analyse critique.
5. **Slides** et script de chaque intervenant, avec une répétition chronométrée.

## Exécution

Prérequis : Python 3.11 ou plus.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python telecharger_donnees.py   # seulement si data/f1/ est vide ou pour mettre à jour
jupyter notebook analyse.ipynb
```

### Contenu du dépôt
- `data/f1/` : CSV du jeu de données Kaggle (sauf `lap_times.csv`).
- `analyse.ipynb` : analyse exploratoire (statuts d'arrivée, domination des écuries, coéquipiers, décomposition de la variance, duels en qualification, transferts, fiabilité).
- `assets/fonts/` : police IBM Plex Sans (licence OFL) utilisée par les graphiques.
- `telecharger_donnees.py` : télécharge et extrait le jeu de données depuis Kaggle.
- `.streamlit/config.toml` : thème des applis (tokens de l'IBM Carbon Design System).
- `archive/parcoursup/` : **ancien sujet abandonné** (Parcoursup 2023 : notebook, prototype d'appli, README d'origine), gardé pour mémoire.
- `requirements.txt` : dépendances Python.
