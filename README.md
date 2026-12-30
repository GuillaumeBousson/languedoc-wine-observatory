# Observatoire viticole du Languedoc

[Note économique · 2 pages](reports/note-economique.pdf) · [Étude complète · 25 pages](reports/etude-viticole.pdf) · [Tableau de bord interactif](https://guillaumebousson.github.io/languedoc-wine-observatory/) · [Équations et exemples · 6 pages](reports/methodes-prevision.pdf)

Dans l’Aude et l’Hérault, les stocks de vins AOP et IGP chez les producteurs ont baissé de **20,3 % en un an** à fin juillet 2026. La récolte s’annonce plus abondante. À quel rythme le vin devra-t-il quitter les chais pour que les stocks restent stables ? Et quels volumes peut-on attendre en 2027 ?

Pour répondre à ces questions, j’ai rapproché dix campagnes de déclarations douanières et les chiffres de marché publiés à l’automne. Les dernières sorties départementales disponibles s’arrêtent en juillet. Il faut donc estimer la fin de 2026 avant de comparer les deux années.

![Sorties mensuelles des vins AOP et IGP. Sept mois observés puis cinq mois estimés en 2026, douze mois prévus en 2027.](reports/figures/sorties-2027.png)

## Ce que l’on peut dire de 2027

Le lissage saisonnier donne **7,34 millions d’hl** pour 2027. En reprenant pour chaque mois le dernier volume observé pour ce même mois, on obtient **7,49 millions**. Sur les quatre années civiles vérifiables, l’erreur absolue moyenne dépasse 620 000 hl pour chacune des deux méthodes.

J’ai aussi testé ce que change l’incertitude sur la fin de 2026. Avec le lissage, les sorties diminueraient de 0,94 % en 2027. Il suffirait pourtant que les cinq derniers mois de 2026 totalisent moins de 2 415 426 hl pour que la même prévision indique une hausse.

## Pourquoi suivre aussi la campagne viticole ?

Les producteurs déclarent leurs stocks au 31 juillet. Pour estimer le prochain inventaire, la période utile va donc d’août 2026 à juillet 2027. Sous les hypothèses médianes de production et d’écart comptable, il faudrait **8,30 millions d’hl de sorties** pour stabiliser le stock, soit 10,8 % de plus que la campagne précédente.

À Faugères, le rouge représente 7 511 hl des 7 907 hl de recul sur les trois codes suivis. En Vallée du Paradis, le rosé explique la hausse des stocks sur les trois codes retenus. Pour distinguer les volumes encore à vendre des lots déjà réservés, je regarderais les contrats et les dates d’enlèvement.

## D’où viennent les 530 501 hl estimés pour août 2026 ?

Le modèle part du niveau estimé à la fin de juillet et lui ajoute l’effet habituel du mois d’août. Dans l’Aude et l’Hérault, cet effet est négatif. Le calcul donne **607 158,43 − 76 657,81 = 530 500,62 hl**, soit 19 557 hl de plus qu’en août 2025.

La page 8 de l’étude compare les neuf estimations pour ce même mois. L’[annexe technique](reports/methodes-prevision.pdf), également intégrée aux pages 20 à 25, explique les équations, le rôle des paramètres et le calcul des erreurs. Le [carnet Python](notebooks/05_Modeles.ipynb) repart des volumes mensuels et vérifie les dix-sept mois de chaque projection.

## Explorer les résultats

Le [tableau de bord](https://guillaumebousson.github.io/languedoc-wine-observatory/) s’ouvre dans le navigateur. Les dix vues permettent de comparer les méthodes, de modifier les hypothèses de sortie et de télécharger les résultats en CSV.

[Prévisions 2027](https://guillaumebousson.github.io/languedoc-wine-observatory/#annee-2027) · [Fiabilité](https://guillaumebousson.github.io/languedoc-wine-observatory/#fiabilite) · [Scénarios de stocks](https://guillaumebousson.github.io/languedoc-wine-observatory/#scenarios)

Pour travailler hors connexion, ouvrir [docs/index.html](docs/index.html) dans le dossier du projet.

<details>
<summary>Aperçu du tableau de bord</summary>

![Comparaison des sorties mensuelles dans la vue Année 2027.](reports/figures/tableau-de-bord.png)

</details>

| Question | Analyse |
| --- | --- |
| Pourquoi le bilan 2023-2024 change-t-il de signe après contrôle ? | [Diagnostic](notebooks/01_Diagnostic.ipynb) · [Sources](data/README.md) |
| Que change le pic de sorties de juin et juillet 2020 ? | [Prévisions de campagne](notebooks/02_Prevision.ipynb) |
| Quelles hypothèses font remonter les stocks ? | [Scénarios](notebooks/03_Scenarios.ipynb) · [Résultats](outputs/README.md) |
| Les indicateurs d’automne améliorent-ils l’estimation ? | [Prévision de 2027](notebooks/04_Calendrier.ipynb) · [Volumes par mois](outputs/mois_civils.csv) |

[Protocole de validation](models/protocole.md) · [Reproduire les calculs avec Python](REPRODUIRE.md) · [Requêtes SQL](sql/observatoire.sql) · [Projet Power BI](powerbi/README.md)

Les sorties de chais ne mesurent pas la consommation finale. Les données départementales couvrent plusieurs interprofessions. Elles ne permettent pas d’isoler les sorties des opérateurs relevant du Conseil interprofessionnel des vins du Languedoc (CIVL).

Guillaume Bousson · Étude indépendante · 30 décembre 2026
