# Formule 1 : le pilote ou la voiture ?

Rapport de mini-projet R5.06 · 2 décembre 2026

> Version en ligne (modifiable, exportable en PDF ou Word) : https://claude.ai/artifact/A9Gx972fMXovhnfR4eBfZC

## 1. Introduction

Dans le résultat d'un pilote de Formule 1, la voiture pèse environ quatre fois plus que le pilote : 79 % contre 21 % sur 1950-2024, une fois le hasard de la course retiré. Ce rapport explique comment un modèle de régression linéaire à effets fixes arrive à ce chiffre, et ce qu'il vaut.

**Le problème.** Les supporters répètent qu'« un vrai champion gagne dans n'importe quelle voiture ». Les ingénieurs répondent que sans la bonne voiture, personne ne gagne. On ne peut pas trancher directement : on n'observe jamais le même pilote dans deux voitures au même moment.

**L'idée.** Deux mécanismes permettent quand même de séparer les deux effets :

- **les coéquipiers** conduisent la même voiture, donc l'écart entre eux mesure la différence entre les pilotes ;
- **les transferts** : 397 des 686 pilotes ayant pris un départ ont changé d'écurie au moins une fois, ce qui permet de comparer les voitures.

**Problématique.** Dans le résultat d'un pilote de F1, quelle part revient au pilote et quelle part revient à la voiture ? Cette part a-t-elle évolué entre les années 1950 et l'ère hybride ?

**Sous-questions**

1. Quelle part des écarts de résultats s'explique par la voiture, quelle part par le pilote ?
2. Cette part a-t-elle changé selon les époques ?
3. Quels pilotes sont les meilleurs une fois l'effet de la voiture retiré ?
4. Quel rôle joue la fiabilité, c'est-à-dire les abandons mécaniques ?

**Objectif du modèle.** Fournir un outil de décision chiffré : le niveau propre de chaque pilote, la valeur de chaque voiture, et une prédiction pour n'importe quel couple pilote-voiture (« Et si Verstappen pilotait une Williams ? »).

## 2. Données

Le jeu de données couvre toute l'histoire du championnat : 75 saisons (1950-2024), 1 125 Grands Prix, 26 759 résultats de course, 861 pilotes et 211 écuries.

**Source :** [Formula 1 World Championship (1950 - 2024)](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020) sur Kaggle, licence CC0 (domaine public), mis à jour le 29 janvier 2025. Les données viennent de l'API Ergast, la base historique de référence des résultats de F1. Elles se présentent comme une base relationnelle : 14 fichiers CSV reliés par des identifiants.

| Fichier | Lignes | Rôle |
| --- | --- | --- |
| results.csv | 26 759 | Table centrale : une ligne par pilote et par course (écurie, grille, position finale, points, statut) |
| races.csv | 1 125 | Saison, manche et circuit de chaque course |
| drivers.csv, constructors.csv | 861 / 212 | Noms des pilotes et des écuries |
| status.csv | 139 | Raison de l'arrivée ou de l'abandon |
| qualifying.csv | 10 494 | Classement des qualifications |
| driver\_standings.csv | 34 863 | Classement du championnat, pour compter les titres |

**Préparation.** Quatre choix rendent les données exploitables :

1. **Les 139 statuts d'arrivée sont regroupés en cinq catégories** : arrivé (`Finished`, `+1 Lap`…), accident (`Accident`, `Collision`, `Spun off`), panne mécanique (`Engine`, `Gearbox`…), non-partant (`Did not qualify`, `Withdrew`) et autre (disqualification, cause inconnue). Une panne ne dit rien du pilote, donc les abandons mécaniques sont exclus de la mesure de performance. Un accident, lui, fait partie de la course du pilote et reste inclus.
2. **Un score de position comparable entre époques.** Les points ne conviennent pas : le barème a changé plusieurs fois. La position brute non plus : le nombre de partants varie de 10 à plus de 30. On utilise la position ramenée entre 0 et 1 parmi les partants : score = 1 − (rang − 1) / (partants − 1), soit 1 pour le vainqueur et 0 pour le dernier.
3. **Une « voiture » est le couple écurie × saison** : la Ferrari de 2004 et celle de 2020 sont deux voitures différentes.
4. **Les 500 miles d'Indianapolis (1950-1960) sont retirés** : cette course comptait pour le championnat, mais elle était courue par des pilotes et des voitures qui ne participaient pas aux autres Grands Prix.

Après préparation, il reste 24 740 départs, dont 17 696 retenus pour mesurer la performance. Aucune valeur ne manque dans les colonnes utilisées. Il y a 81 positions en double dans les années 1950-1960 : à l'époque, plusieurs pilotes pouvaient se partager une même voiture. Les données de qualification ne sont complètes qu'à partir de 2003.

## 3. Analyse des données

L'analyse exploratoire montre que la voiture pèse de plus en plus lourd. Elle montre aussi que le hasard a fortement reculé, ce qui complique la comparaison entre époques. Tous les calculs sont dans le notebook `analyse.ipynb`.

**Domination des écuries.** Certaines saisons, une seule écurie gagne presque tout : Red Bull en 2023 (95 % des victoires), McLaren en 1988 (94 %), Mercedes en 2016 (90 %). Un tel écart ne peut pas venir des seuls pilotes.

**Coéquipiers et part de la voiture.** Deux coéquipiers conduisent la même voiture. Si la voiture expliquait tout, ils finiraient côte à côte. La corrélation entre leurs scores dans une même course mesure donc le poids de la voiture. Une ANOVA à un facteur donne la même information sous une autre forme : la part de la variance des scores expliquée par la voiture. On la mesure par l'ε² (epsilon carré), qui corrige le biais du η² quand les groupes sont petits.

| Époque | Corrélation entre coéquipiers | Part de la variance expliquée par la voiture (ε²) | Abandons mécaniques |
| --- | --- | --- | --- |
| 1950-1969 | 0,15 | 12 % | 40 % des départs |
| 1970-1989 | 0,22 | 17 % | 33 à 40 % |
| 1990-2013 | 0,33 | 35 % | 19 à 31 % |
| 2014-2024 (hybride) | 0,55 | 51 % | 6 à 11 % |
| Toutes époques | 0,39 | 34 % | 27 % |

Les trois colonnes racontent la même histoire. Les voitures sont devenues plus fiables, les coéquipiers finissent plus proches, et la voiture explique une part croissante des résultats.

**Le piège du hasard.** Les abandons mécaniques sont passés de 40 % des départs dans les années 1950-1960 à 6 % dans les années 2020. Plus une époque est aléatoire, plus la part de la voiture *et* celle du pilote baissent mécaniquement. Pour comparer les époques, le modèle devra donc raisonner en **part relative** voiture / pilote, une fois le hasard retiré.

**Duels de qualification (2003-2024).** La qualification est la mesure la plus pure de la vitesse : un seul tour, la même voiture que le coéquipier. Verstappen devance son coéquipier dans 78 % des qualifications (162 sur 208), Russell dans 75 %, Alonso dans 73 % (280 sur 384). Mais ces pourcentages dépendent du niveau des coéquipiers rencontrés.

**Transferts.** Quand on suit un pilote face à ses coéquipiers successifs, deux choses apparaissent. Le niveau de ses résultats suit sa voiture : chez Hamilton et Vettel, leurs coéquipiers montent et descendent avec eux. L'écart avec les coéquipiers, lui, mesure le pilote : chez Alonso, il est positif presque chaque saison, quelle que soit l'écurie.

**Ce que l'exploration ne peut pas faire.** Un pilote ne conduit qu'une voiture par saison, donc les deux effets se recouvrent : connaître le pilote en plus de la voiture n'ajoute que 3 points de variance expliquée (37 % contre 34 %). Pour séparer proprement les deux, il faut un modèle qui exploite les changements d'écurie.

## 4. Méthodologie

Le modèle est une régression linéaire à effets fixes : chaque résultat est la somme d'un effet pilote, d'un effet voiture et d'une erreur. Il est estimé par moindres carrés ordinaires. C'est une méthode statistique classique, sans apprentissage automatique, conformément au sujet.

**Le modèle.** Pour le pilote *i* au volant de la voiture *j* (une écurie pendant une saison) dans une course *c* :

$$\text{score}_{ijc} = \alpha_i + \gamma_j + \varepsilon_{ijc}$$

- α (alpha) est l'**effet pilote** : son niveau propre, supposé constant sur sa carrière.
- γ (gamma) est l'**effet voiture** : la performance de l'écurie cette saison-là.
- ε (epsilon) regroupe tout le reste : incidents, stratégie, météo, forme du jour.

Les effets pilotes sont centrés sur 0. Un effet de +0,10 signifie un score supérieur de 0,10 à celui d'un pilote moyen dans la même voiture, soit environ 2 places sur une grille de 20.

**Pourquoi les deux effets sont séparables.** Si chaque pilote gardait toujours la même voiture, α et γ seraient confondus. Mais chaque voiture a deux pilotes, et les pilotes changent d'écurie. Ces liens forment un réseau. On garde sa plus grande partie connexe, où tous les pilotes sont comparables entre eux par une chaîne de coéquipiers. On retient aussi deux seuils : au moins 20 courses par pilote et au moins 5 résultats par voiture. L'échantillon final compte 190 pilotes, 700 voitures et 15 196 résultats, soit 86 % des résultats de performance.

**Estimation.** Le modèle contient une variable indicatrice par voiture et par pilote, sauf un pilote de référence pour éviter la colinéarité, soit 889 paramètres. La matrice de plan est creuse, et le système des équations normales se résout en moins d'une seconde. Le code est dans `f1.py`.

**Hypothèses**

1. Les effets sont **additifs** : pas d'interaction entre un pilote et une voiture.
2. Le niveau d'un pilote est **constant** sur sa carrière.
3. Les deux pilotes d'une écurie ont **la même voiture**, sans consignes d'équipe.
4. Les erreurs sont **indépendantes** d'une course à l'autre.

**Décomposition de la variance.** Le modèle sépare exactement la variance du score en quatre parts :

$$\mathrm{Var}(\text{score}) = \mathrm{Var}(\alpha) + \mathrm{Var}(\gamma) + 2\,\mathrm{Cov}(\alpha, \gamma) + \mathrm{Var}(\varepsilon)$$

La covariance est positive quand les bons pilotes conduisent les bonnes voitures. La **part relative de la voiture**, Var(γ) / (Var(γ) + Var(α)), répond directement à la problématique. Elle retire le hasard, ce qui permet de comparer des époques plus ou moins aléatoires.

**Tests et validation**

- **Test F emboîté** : le modèle voiture + pilote fait-il significativement mieux que le modèle voiture seule ?
- **Validation hors échantillon** : on estime le modèle sur 80 % des courses, tirées au hasard, puis on prédit les 20 % restantes.
- **Validation externe** : le classement des pilotes est-il cohérent avec les titres de champion du monde, que le modèle ne connaît pas ?
- **Robustesse** : autres seuils, sans les accidents, depuis 1990 seulement, estimations sur deux moitiés de courses, et bootstrap de 200 rééchantillonnages pour l'incertitude du classement.

## 5. Résultats

La voiture explique 79 % de ce qui est explicable dans les résultats, le pilote 21 %, et la part de la voiture a nettement augmenté depuis les années 1950. Le pilote compte quand même : son effet est très significatif.

**Qualité de l'ajustement.** Le modèle explique 40 % de la variance des résultats (R² = 0,398 ; R² ajusté = 0,361). L'écart-type des résidus vaut 0,23, soit environ 4 places sur une grille de 20 : une course de F1 reste très incertaine. Les résidus sont centrés et à peu près symétriques.

**L'effet pilote est significatif.** Le test F emboîté compare le modèle complet au modèle voiture seule. Le R² passe de 0,373 à 0,398, et F(189, 14 307) = 3,21 avec p ≈ 6 × 10⁻⁴⁴. On rejette l'hypothèse « seule la voiture compte ».

**Décomposition de la variance**

| Époque | Voiture | Pilote | 2 Cov | Hasard | Pilotes dans le modèle |
| --- | --- | --- | --- | --- | --- |
| 1950-1969 | 23 % | 17 % | −10 % | 71 % | 25 |
| 1970-1989 | 20 % | 8 % | −4 % | 76 % | 62 |
| 1990-2013 | 26 % | 10 % | 1 % | 63 % | 90 |
| 2014-2024 (hybride) | 39 % | 8 % | 5 % | 47 % | 38 |
| Toutes époques | 32 % | 9 % | −1 % | 60 % | 190 |

Une fois le hasard retiré, la part relative de la voiture augmente d'une époque à l'autre :

![Décomposition de la variance par époque](figures/decomposition.png)

*Source : modele.ipynb, section 4 · régression à effets fixes estimée sur chaque époque · Kaggle, 1950-2024.*

La hausse se voit en part relative, donc elle ne vient pas seulement du recul du hasard. À l'ère hybride, la covariance devient positive (5 %) : les meilleurs pilotes conduisent un peu plus souvent les meilleures voitures.

**Classement des pilotes une fois la voiture retirée** (toutes époques, au moins 50 courses, 106 pilotes)

| Rang | Pilote | Période | Places gagnées | Titres |
| --- | --- | --- | --- | --- |
| 1 | Max Verstappen | 2015-2024 | +3,8 | 4 |
| 2 | Emerson Fittipaldi | 1970-1980 | +3,7 | 2 |
| 3 | Jackie Stewart | 1965-1973 | +3,4 | 3 |
| 4 | Lando Norris | 2019-2024 | +3,3 | 0 |
| 5 | Charles Leclerc | 2018-2024 | +3,1 | 0 |
| 6 | Elio de Angelis | 1979-1986 | +2,9 | 0 |
| 7 | Fernando Alonso | 2001-2024 | +2,9 | 2 |
| 8 | Carlos Sainz | 2015-2024 | +2,6 | 0 |
| 9 | Pierre Gasly | 2017-2024 | +2,5 | 0 |
| 10 | Bruce McLaren | 1958-1970 | +2,5 | 0 |

![Classement des pilotes](figures/classement.png)

« Places gagnées » se lit par rapport à un pilote moyen dans la même voiture, sur une grille de 20. Le modèle ne connaît pas les titres, et pourtant les champions du monde ont en moyenne un effet de +1,5 place, contre +0,1 pour les autres. La corrélation de Spearman avec le nombre de titres vaut ρ = 0,43 (p ≈ 6 × 10⁻⁶). L'effet pilote mesure donc quelque chose de réel. Des pilotes jamais titrés, comme Norris ou Leclerc, ont surtout manqué d'une voiture dominante.

**Robustesse.** La part relative de la voiture reste entre 77 et 79 % avec un seuil de 10 ou 40 courses, ou depuis 1990 seulement. Elle monte à 87 % sans les accidents. Les effets pilotes estimés sur les courses paires et impaires concordent, mais modestement (r = 0,32). Le bootstrap sur l'ère hybride montre que Verstappen se détache, avec un intervalle de confiance à 90 % d'environ +2,3 à +4,2 places. Derrière lui, les intervalles se chevauchent : Norris, Leclerc, Sainz, Gasly, Alonso et Hamilton sont statistiquement indiscernables.

**Validation hors échantillon** (2 747 résultats de courses mises de côté)

| Modèle | Erreur moyenne (places) | R² hors échantillon |
| --- | --- | --- |
| Aucun (moyenne générale) | 4,65 | 0 % |
| Voiture seule | 3,51 | 29,2 % |
| Pilote + voiture | 3,46 | 30,1 % |

Le modèle prédit bien mieux que l'absence de modèle. Ajouter le pilote n'améliore que très peu la prédiction d'une course isolée. Le R² chute de 40 % en estimation à 30 % sur des courses inconnues : avec 889 paramètres, le modèle s'ajuste en partie au bruit de ses données.

**Démonstration « Et si… ? ».** Le modèle de l'ère hybride met n'importe quel pilote dans n'importe quelle voiture : score attendu = effet pilote + effet voiture.

| Scénario | Position moyenne attendue | Pilotes réels de cette voiture |
| --- | --- | --- |
| Verstappen dans la Williams 2024 | 11,8e | Albon 13,6e · Sargeant 17,1e |
| Alonso dans la Red Bull 2023 | 3,7e | Verstappen 1,3e · Pérez 5,9e |
| Hamilton dans la Haas 2024 | 10,0e | Magnussen 13,4e · Hülkenberg 11,3e |
| Norris dans la Mercedes 2016 | 1,4e | Hamilton 2,9e · Rosberg 3,0e |

La voiture fixe le niveau, le pilote fait gagner ou perdre quelques places. L'application de démonstration rend ces scénarios interactifs.

## 6. Analyse critique

Le modèle répond clairement à la question posée, mais il simplifie la réalité sur plusieurs points. Ses estimations pilote par pilote restent bruitées.

**Forces**

- **Simple et interprétable.** Chaque coefficient se lit en places gagnées, et la décomposition de la variance donne une réponse directe à la problématique.
- **Identification explicite.** Le modèle sépare pilote et voiture grâce à une information concrète, les changements d'écurie et les coéquipiers, et non grâce à une hypothèse invérifiable.
- **Validé de quatre façons** : test F, prédiction de courses inconnues, cohérence avec les titres, robustesse aux seuils et à l'échantillon.
- **Cohérent avec la littérature.** Bell et al. (2016) ont mené une analyse comparable et conclu que l'écurie pèse beaucoup plus que le pilote. Leurs chiffres exacts n'ont pas été vérifiés pour ce rapport.

**Faiblesses**

- **Biais de faible mobilité.** Quand peu de pilotes changent d'écurie, les effets pilote et voiture sont mal séparés, et la covariance est sous-estimée, voire négative. C'est probablement le cas avant 1970, avec seulement 25 pilotes dans le modèle de l'époque.
- **Effet pilote constant.** Le modèle ignore la progression des jeunes pilotes et le déclin des anciens, comme Schumacher en 2010-2012.
- **Même voiture pour les deux coéquipiers.** Les consignes d'équipe et les différences de matériel sont attribuées au pilote.
- **Variable bornée.** Le score va de 0 à 1, alors que le modèle est linéaire : les extrêmes sont mal prédits, et les meilleures voitures un peu sous-estimées.
- **Effets bruités.** La concordance entre deux moitiés de carrière est modeste (r = 0,32), et deux pilotes voisins dans le classement ne sont pas significativement différents.
- **Léger sur-ajustement.** Le R² passe de 40 % en estimation à 30 % sur des courses inconnues.
- **Comparaisons entre époques fragiles.** Un pilote n'est comparé qu'à ceux à qui une chaîne de coéquipiers le relie. Comparer Stewart et Verstappen repose sur une longue chaîne.

**Pistes d'amélioration**

1. **Un effet pilote par période** (par exemple pilote × tranche de trois saisons), pour suivre l'évolution d'un pilote au fil de sa carrière.
2. **Une régression pénalisée (ridge) ou un modèle à effets aléatoires**, pour réduire le bruit sur les pilotes à peu de courses.
3. **Un modèle sur les temps de qualification**, en écart au coéquipier en %, plus précis que la position en course.
4. **Les saisons 2025-2026**, avec la base ouverte F1DB, mise à jour après chaque course.

## 7. Conclusion et reproductibilité

Non, un champion ne gagne pas dans n'importe quelle voiture : la voiture fait environ 79 % de la différence, et 83 % à l'ère hybride. Le pilote reste un facteur réel et significatif. Les meilleurs gagnent 2 à 4 places par rapport à un pilote moyen dans la même voiture, mais aucun ne peut compenser une voiture du milieu de grille : Verstappen dans la Williams de 2024 finirait vers la 12e place.

La régression linéaire à effets fixes s'est montrée adaptée. Elle est simple, interprétable, validée hors échantillon et cohérente avec le palmarès. Ses limites portent surtout sur la précision pilote par pilote et sur les comparaisons entre époques éloignées.

**Reproduire les résultats.** Tout le code est dans le dépôt GitHub [r5.06-projet](https://github.com/Lydrownn/r5.06-projet) :

| Fichier | Contenu |
| --- | --- |
| `telecharger_donnees.py` | Télécharge le jeu de données depuis Kaggle |
| `projet_f1.ipynb` | Notebook unique regroupant `analyse.ipynb` (partie 1) et `modele.ipynb` (partie 2) |
| `analyse.ipynb` | Analyse exploratoire (section 3) |
| `f1.py` | Préparation des données et modèle à effets fixes |
| `modele.ipynb` | Estimation, tests, décomposition, robustesse, validation (sections 4 et 5) |
| `demo/index.html` | Application de démonstration interactive, générée par `construire_demo.py` |

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook projet_f1.ipynb
```

**Sources**

- [Formula 1 World Championship (1950 - 2024)](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020), Kaggle, licence CC0.
- [IBM Carbon Design System](https://carbondesignsystem.com/) pour les couleurs, la typographie et les animations des graphiques et de l'application.
