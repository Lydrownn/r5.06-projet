# Déroulé de l'oral : 15 minutes à 3

Le seul support est la démo : ouvrir `demo/index.html` dans un navigateur en plein écran (F11) et
passer d'un écran à l'autre avec les flèches ← →. Chaque écran indique en haut à droite qui parle.
Les notebooks `analyse.ipynb` et `modele.ipynb` restent ouverts dans un autre onglet si le jury veut voir le code.

| Écran | Orateur | Durée | Ce que couvre l'écran (grille) |
|---|---|---|---|
| 01 Accueil | 1 | 1 min | Contexte, choix du sujet |
| 02 Sondage | 1 | 1 min 30 | Problématique, avec la salle |
| 03 La méthode | 1 | 2 min 30 | Nettoyage des données, choix et justification du modèle |
| 04 Le hasard recule | 2 | 1 min 30 | Analyse des données, justification d'un choix |
| 05 Qui est le meilleur ? | 2 | 2 min | Résultats, interprétation |
| 06 Confiance | 2 | 1 min 30 | Précision, comparaison de modèles, esprit critique |
| 07 Et si… ? | 3 | 3 min | Démonstration, test d'une valeur aléatoire, explicabilité |
| 08 Verdict | 3 | 2 min | Réponse à la problématique, décision, limites |

---

## Orateur 1 : contexte et démarche (5 min)

**01 Accueil.** « Un champion gagne dans n'importe quelle voiture » : c'est ce que répètent les supporters.
On a voulu le vérifier avec les données : 75 saisons, 1 125 Grands Prix, près de 27 000 résultats (Kaggle, licence CC0).
La question : *quelle part du résultat revient au pilote, et quelle part à la voiture ?*

**02 Sondage.** Demander à la salle ou au jury : « Selon vous, combien pour la voiture ? » Régler le curseur
sur leur réponse, puis cliquer sur **Révéler**. Réponse : 79 % pour la voiture. Montrer la hausse par époque,
de 58 % à 83 %. Ne pas tout expliquer : « on va voir comment on obtient ce chiffre ».

**03 La méthode.**
- Entonnoir : on part de 26 759 résultats. On retire les non-partants et Indianapolis, couru avec d'autres règles.
  On retire surtout les **pannes mécaniques** : une panne ne dit rien du pilote. Enfin, on retire les pilotes et
  voitures trop peu observés. Il reste 15 196 résultats.
- Formule : score = pilote + voiture + hasard. Le score ramène la position entre 0 et 1.
- Pourquoi ce modèle : (1) il **sépare** les deux effets, grâce aux pilotes qui changent d'écurie et aux coéquipiers ;
  (2) il est **interprétable**, chaque coefficient se lit en places ; (3) il est **testable**.
- Si on vous demande « pourquoi pas du machine learning ? » : une forêt aléatoire prédirait aussi bien,
  mais elle ne donnerait pas la part du pilote et celle de la voiture. C'est pourtant la question posée.

## Orateur 2 : résultats et précision (5 min)

**04 Le hasard recule.** Dans les années 1950, 40 % des départs finissaient en panne, contre 6 % aujourd'hui.
C'est pour cela qu'on raisonne en **part relative** voiture / pilote : sinon, une époque pleine de pannes
paraîtrait « sans voiture ni pilote ».

**05 Qui est le meilleur ?** Demander un pronostic, cliquer sur une puce, puis sur **Révéler**. Ce classement est le
« niveau pilote » une fois la voiture retirée, en places gagnées face à un pilote moyen dans la même voiture.
Verstappen est en tête (+3 places environ). Basculer sur « Toutes époques » si on a le temps.
Point honnête : deux pilotes voisins ne sont pas significativement différents (bootstrap).

**06 Confiance.**
- On a mis de côté 20 % des courses, que le modèle n'a jamais vues. Notre modèle se trompe de 3,46 places
  en moyenne, contre 4,65 sans modèle : il est utile.
- Comparaison de modèles : avec la voiture seule, l'erreur est de 3,51 places. Le pilote améliore peu la prédiction
  d'une course isolée, mais le test F prouve qu'il compte (p ≈ 10⁻⁴⁴).
- R² de 40 %. Le reste, c'est le hasard de la course : environ ±4 places sur une course.
- Contrôle externe : le modèle ne connaît pas les titres, pourtant les champions ont un effet de +1,5 place.

## Orateur 3 : démonstration et décision (5 min)

**07 Et si… ?** C'est la démo en direct.
1. Scénario de départ : Verstappen dans la Williams 2024. Lire l'équation à voix haute : « la voiture seule vaut P15,
   Verstappen apporte +3,2 places, donc P11,8 en moyenne ». C'est l'**explication de la valeur**.
2. La bande violette, c'est l'incertitude : ±4 places, la plage où tombent environ deux courses sur trois.
3. Cliquer sur **Surprends-moi** pour tester une valeur aléatoire, puis lire le nouveau calcul.
4. Laisser le jury choisir un pilote et une voiture.

**08 Verdict.** Non, un champion ne gagne pas dans n'importe quelle voiture : 79 % voiture, 21 % pilote,
soit environ 4 fois plus. Décision : pour gagner, une écurie doit d'abord construire la meilleure voiture.
Un pilote d'élite apporte 2 à 4 places, ce qui est décisif seulement quand les voitures se tiennent.
Citer deux limites (niveau constant, époques lointaines) et une piste (effet pilote par période).
Revenir au sondage : « vous aviez dit X %, le modèle dit 79 % ».

---

## Questions probables du jury

- **Pourquoi seulement R² = 40 % ?** Une course dépend d'incidents, de la stratégie et de la météo, imprévisibles
  à partir de « qui conduit quoi ». Le modèle prédit une position moyenne, pas une course.
- **Pourquoi exclure les pannes et pas les accidents ?** Une panne vient de la voiture. Un accident est souvent une erreur
  du pilote. On a vérifié que sans les accidents, la voiture monte à 87 % : la conclusion ne change pas.
- **Comment séparer pilote et voiture si un pilote n'a qu'une voiture par saison ?** Grâce aux coéquipiers (même voiture,
  deux pilotes) et aux transferts. On garde la plus grande partie connexe du réseau pilotes–voitures.
- **Le classement est-il fiable ?** Les écarts nets oui, les écarts entre voisins non (bootstrap et moitiés de courses,
  r = 0,32). Verstappen se détache sur l'ère hybride.
- **Pourquoi la covariance est négative sur toute l'histoire ?** Biais de faible mobilité avant 1970 (25 pilotes seulement).
  Elle est positive à l'ère hybride : les bons pilotes conduisent les bonnes voitures.
