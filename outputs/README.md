# Résultats de l’étude

Les tableaux sont au format CSV. Les volumes sont exprimés en hectolitres, sauf mention contraire. Le point marque les décimales. Dans la [base SQLite](../data/observatoire.sqlite), les tables et les vues portent le même nom que les fichiers correspondants.

## Volumes, stocks et marchés

| Pour retrouver… | Consulter |
| --- | --- |
| Les sorties par mois et le rôle de chaque département dans la variation annuelle | [Série mensuelle](mensuel.csv) · [Contributions](contributions.csv) |
| Les stocks à la production par couleur, catégorie et produit | [Disponibilités](disponibilites.csv) · [Produits](fiches.csv) · [Codes et lignes sources](stock_codes.csv) |
| Les dénominations du CIVL et la distinction avec le Pays d’Oc | [Référentiel](referentiel.csv) |
| Les contrats et les prix du vrac IGP | [Point de marché](point_marche.csv) · [Séries](vrac.csv) |
| Les vérifications de mars 2024 et de mai 2025 | [Contrôle national](controle_national.csv) · [Écarts par département](../data/processed/alertes.csv) |

## Paramètres des modèles

Les trois tables portent sur les ajustements arrêtés à juillet 2026. Pour suivre un exemple, consulter les [équations](../reports/methodes-prevision.pdf) ou exécuter le [carnet Python](../notebooks/05_Modeles.ipynb).

| Table | Comment la lire |
| --- | --- |
| [États du lissage](etats_lissage.csv) | Pour chaque série et chaque variante, additionner le niveau final et l’effet du mois en hl. Les poids alpha et gamma sont sans unité. Le profil de douze mois se répète ensuite. |
| [Coefficients des SARIMA](coefficients_sarima.csv) | Les deux coefficients de moyenne mobile sont sans unité. L’intervention éventuelle est exprimée en hl par mois et la variance en hl². Une case vide indique un modèle sans indicatrice. |
| [Décomposition de Ridge](detail_ridge.csv) | Chaque pas comporte onze lignes. Multiplier chaque valeur standardisée par son coefficient en hl. Faire la somme des contributions et ajouter la constante une seule fois. La prévision et la constante sont répétées sur chaque ligne. |

## Prévisions

Pour comparer les méthodes, choisir d’abord une série et un horizon. Dans [performance.csv](performance.csv), le groupe `Juillet` mesure la capacité à prévoir une campagne entière à douze mois. Le groupe `Ensemble` inclut aussi les prévisions faites en cours de campagne.

- [Prévisions cumulées](previsions_cumulees.csv) et [mensuelles](previsions_mensuelles.csv) donnent les volumes prévus et observés pour chaque date de départ. Le volume observé reste vide si l’échéance dépasse juillet 2026.
- [Comparaison de juillet](comparaison_juillet.csv) indique comment le classement change lorsqu’une campagne sort de la moyenne. Un gain positif indique une erreur plus faible que celle de la reconduction saisonnière.
- [Pic de 2020](choc_2020.csv), [correction du biais](biais_historique.csv) et [comparaisons entre méthodes](comparaison.csv) détaillent les tests de sensibilité.

Le dossier [complements](complements) regroupe les calculs sur le seul volume total avec sept méthodes. Pour retrouver les chiffres des rapports, utiliser les tableaux ci-dessus.

## Fin de 2026 et année civile 2027

| Tableau | Lecture |
| --- | --- |
| [Comparaison mensuelle](mois_civils.csv) | Une colonne pour les chiffres observés en 2025, deux pour distinguer l’observé et l’estimé en 2026, une pour la prévision de 2027. |
| [Dix-sept mois](perspectives_mensuelles.csv) · [Cumuls](perspectives_annuelles.csv) | Les pas 1 à 5 complètent 2026, les pas 1 à 12 forment la campagne et les pas 6 à 17 donnent l’année 2027. |
| [Sorties du bassin](bassin_evolution.csv) · [Test de conjoncture](test_conjoncture.csv) | Effet de la transposition des variations du bassin et du vrac sur les cinq mois à estimer. |
| [Trajectoires](trajectoires_longues.csv) · [Cumuls par période](cumuls_calendrier.csv) | Toutes les dates de départ. Le champ `n_obs` indique combien de mois sont observés. Un cumul partiel ne donne lieu à aucun score. |
| [Départs de juillet](historique_juillet.csv) · [Scores](scores_calendrier.csv) | Filtrer sur la période « Année civile » et le groupe « Juillet » dans les scores pour les quatre années comparables. Les autres origines conservent les mêmes horizons en décalant les mois. |
| [Influence de chaque année](influence_civile.csv) · [Fenêtre courte](sensibilite_fenetre.csv) | Gain par rapport à la reconduction et comparaison sur un apprentissage de 36 mois. |
| [Évolution annuelle](variations_civiles.csv) | Le millésime est celui de l’année cible. La ligne 2026 reconstitue la prévision faite avec un historique arrêté à juillet 2025. Pour l’estimation de 2026 au 30 décembre, prendre la base de comparaison de la ligne 2027. |

## Scénarios de stocks

La [grille](grille.csv) croise trois estimations de production AOP et IGP, trois rythmes de sortie et quatre hypothèses d’écart comptable. Le [bilan par catégorie](pont_categories.csv) détaille les écarts des trois campagnes disponibles. Les [scénarios appariés](scenarios_apparies.csv) conservent la composition et l’écart d’une même campagne.

Les [seuils](seuils.csv) indiquent quels volumes stabiliseraient le stock. Les [simulations par segment](scenarios.csv) mesurent séparément l’effet arithmétique d’une variation des sorties d’une catégorie dans un département.

[Protocole statistique](../models/protocole.md) · [Retour à l’observatoire](../README.md)
