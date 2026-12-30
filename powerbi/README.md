# Observatoire viticole dans Power BI

Le rapport réunit dix pages et dix-sept tables. Les données sont intégrées au modèle. Aucune connexion à une base externe n’est nécessaire.

## Ouvrir le rapport

1. Conserver [Vignes.pbip](Vignes.pbip), `Vignes.Report` et `Vignes.SemanticModel` dans le même dossier.
2. Ouvrir le fichier PBIP dans une version de Power BI Desktop compatible avec les rapports PBIR.
3. Choisir **Actualiser** pour charger les données. Le [thème du rapport](Languedoc.json) peut être importé depuis Desktop.

Sur la page du bilan, les quatre segments totalisent 7 488 948 hl de sorties en 2025-2026. Pour consulter les stocks, sélectionner une seule date. Au 31 juillet 2026, le total arrondi est de 3 195 062 hl.

## Interpréter les simulations

La page 5 mesure l’effet d’une variation des sorties sur un seul segment. La page 7 permet de comparer trois scénarios de campagne. Pour lire ces derniers, choisir une hypothèse de production et un écart comptable. Avec les deux valeurs médianes et des sorties stables, le stock calculé atteint 4 004 334 hl.

La page 9 compare les prévisions à douze mois sur les cinq campagnes complètes. Un gain positif signifie que le lissage a fait mieux que la reconduction de l’année précédente. La dernière colonne donne le gain moyen lorsqu’on retire cette campagne du calcul.

Les filtres portent sur les visuels de la même table. Chaque modèle, horizon ou scénario représente une hypothèse distincte. Additionner les lignes de plusieurs hypothèses compterait les mêmes volumes plusieurs fois.

## De la fin de 2026 à décembre 2027

Sur la page 10, la première table compare les estimations d’août à décembre et les réalisations connues. La case du volume observé pour 2026 reste vide. La seconde isole les cinq mois de 2026 à estimer, les sept mois communs à la campagne et à l’année civile, puis les cinq mois de la campagne suivante. La troisième table permet de comparer les erreurs sur 2022 à 2025.

Chaque ligne correspond à une méthode appliquée au total AOP et IGP. Les trois tables sont indépendantes. Les séries par catégorie sont accessibles dans la vue Année 2027 du tableau de bord HTML.

## Mettre à jour les données

**Actualiser** relit les données intégrées. Pour reconstruire le modèle depuis les tableaux CSV, le script [powerbi.py](../src/powerbi.py) régénère les définitions du projet. Conserver les modifications personnelles dans une copie.

[Tableau de bord HTML](../docs/index.html) · [Retour à l’observatoire](../README.md)
