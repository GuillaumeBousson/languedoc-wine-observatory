# Dictionnaire des données

Les [21 fichiers des Douanes](raw) couvrent les sorties de chais, les stocks et les récoltes. Le [registre](sources.csv) donne la provenance, la date de consultation, la taille et l’empreinte SHA-256 de chaque fichier. Les [tables extraites](processed) expriment les volumes en hectolitres. Une date mensuelle désigne le premier jour du mois, une date de prévision le dernier. Pour les stocks, la date correspond à celle de l’inventaire.

| Table | Grain | Clé ou mesure principale |
| --- | --- | --- |
| flux_ig | 480 observations | date, code_dept et volume ig_mois_hl |
| ventilation | 960 observations | date, code_dept, categorie et deux lectures du flux |
| controle_161a et alertes | 480 contrôles dont huit écarts chiffrés | fichier, feuille_ou_membre et ligne |
| stocks_production | 96 stocks | date_stock, code_dept, categorie et couleur |
| faugeres | 12 stocks | date_stock et code_produit |
| production | 72 observations | annee, code_dept, categorie et couleur |
| bilan_11_34 | 10 campagnes | sorties annuelles, stocks et mois équivalents quand disponibles |

## Pourquoi le bilan 2023-2024 change-t-il de signe ?

Dans la feuille de mars 2024, la colonne IGP affiche 120 hl pour l’Aude. Or le cumul des vins avec indication géographique (IG) augmente de 412 423 hl sur le mois, dont 72 470 hl d’AOP. Si le chiffre des AOP est exact, il reste **339 953 hl d’IGP**. C’est le nombre qui figure une ligne plus haut.

Sur les 95 lignes nationales comparables, le même décalage apparaît 95 fois, dont 66 avec un volume non nul. Pour l’Aude et l’Hérault, additionner les colonnes mensuelles conduit à une baisse annuelle de 7,15 %. Repartir des cumuls donne une hausse de 0,88 %. Le total de l’étude vient des cumuls. La ventilation entre AOP et IGP reste une hypothèse, sans rectification officielle.

En mai 2025, les 96 valeurs de la colonne des vins sans IG reproduisent celles d’avril. Sur 86 lignes, elles divergent des flux déduits des cumuls. Les colonnes AOP et IGP concordent avec les cumuls IG. Le calcul des sorties avec indication géographique reste donc inchangé.

[Feuille de contrôle nationale](../outputs/controle_national.csv) · [Détail des écarts](processed/alertes.csv)

## Règles d’extraction

1. `sorties.py` lit les états 161 A, dont les anciens onglets d’août communs à A et B. Dans l’archive 2016, les fichiers de type 1 et le fichier d’août sont utilisés. La note de septembre 2017, ligne 130, explicite le changement de champ de mai 2016. Les campagnes complètes retenues sont postérieures à celui-ci.
2. `controle_161a.csv` donne la cellule source via fichier, feuille ou membre et numéro de ligne. Pour chaque mois normal, les colonnes B, C, D, E, F et I contiennent AOP, IGP, antérieurs IG, cumul IG, sans IG et total mensuel. Pour les feuilles communes d’août, B, C, D et E contiennent AOP, IGP, sans IG et total. Le cumul IG de ces seuls mois est construit par somme des deux catégories et les antérieurs sont fixés à zéro.
3. `flux_ig.csv` est la table principale, une ligne par département et mois. Le flux IG en hl est égal au cumul IG moins les antérieurs IG. L’égalité entre cumul du mois précédent et antérieurs est contrôlée dans chaque campagne. Le total de douze flux est vérifié contre juillet. Les sorties recouvrent les récoltants et les négociants vinificateurs. Une sortie ne mesure ni une vente en magasin ni la consommation finale.
4. `ventilation.csv` conserve les deux lectures de mars 2024 dans `publie_hl` et `analyse_hl`. Les écarts de mai 2025 concernent les vins sans IG. Les quatre départements comptent au total huit écarts chiffrés. En juin 2018, l’en-tête interne indique « MAI ». Le nom de l’onglet et les raccords aux cumuls de mai et de juillet confirment le mois de juin. La colonne `alerte_entete` signale cette discordance.
5. Les contrôles ecart_total_hl, ecart_ig_hl et ecart_chaine_hl correspondent respectivement à (B+C+sans IG) moins le total mensuel, (B+C) moins le flux IG et cumul IG précédent moins antérieurs. ecart_hors_ig_hl vaut total mensuel moins sans IG moins flux IG. Le programme s'arrête si les mois en anomalie changent afin d’éviter de reporter une ancienne interprétation sur un fichier rectifié.
6. `stocks.py` lit les quatre inventaires au 31 juillet 2023 à 2026. `stocks_production.csv` contient les stocks par département, catégorie et couleur. Les IGP avec et sans cépage sont additionnées. `faugeres.csv` isole trois codes produits, sans l’eau-de-vie, indépendamment des départements. Ne jamais sommer deux dates d'inventaire. Une valeur masquée ne vaut pas zéro. Une cellule vide du bilan correspond à une année hors de l’extrait de stocks.
7. `production.py` prend les colonnes H à J et L à N des déclarations 2023 à 2025, sans la rubrique spéciale VSI/VCI. `production.csv` décrit la récolte de l’année civile. La récolte 2025 éclaire la campagne 2025-2026. Pas d’équation comptable forcée entre production, sorties et variation des stocks. Les flux intermédiaires et les changements de catégorie ne sont pas tous observables.

## Interroger la base

Les départements sont des codes texte dans la base. Pour extraire les contributions de la dernière campagne en conservant la trace de l’hypothèse de ventilation, utiliser la vue suivante.

```sql
SELECT departement, categorie, volume_hl, ecart_hl,
       ROUND(contribution_points, 2) AS points, reconstitution
FROM contributions
WHERE campagne = '2025-2026'
ORDER BY ecart_hl;
```

Les vues `mensuel`, `contributions` et `disponibilites` portent sur l’Aude et l’Hérault. La vue `geographie` inclut aussi le Gard et les Pyrénées-Orientales. Dans `previsions_cumulees`, un même mois peut entrer dans plusieurs prévisions. Filtrer la série, la date de départ, la méthode et l’horizon avant de lire un cumul.

## Conjoncture et dénominations

Le dossier [contexte](contexte) contient six tables. Le [manifeste](contexte_manifest.csv) permet de vérifier que les copies locales n’ont pas changé. Pour contrôler les chiffres retranscrits, le fichier [references.csv](contexte/references.csv) indique les pages et diapositives d’origine.

- **denominations** regroupe les noms de l’article 1-1 en vigueur au 22 mai 2026 et distingue le Pays d’Oc. La liste sert à identifier un champ institutionnel. Elle ne constitue pas un classement des signes de qualité. Les apostrophes sont harmonisées. La table referentiel relie chaque nom aux seuls codes étudiés. Un code absent signifie « hors sélection ».
- **vrac_source** reprend les graphiques 287 à 293, 295 et 297 publiés le 21 décembre. c2024 à c2026 désignent les années de début de campagne. Pour les volumes, rang compte les semaines cumulées de 1 à 17. Pour les prix, il compte les mois d’août à novembre. Les valeurs sont conservées sur l’échelle de chaque graphique source. Seuls les ratios comparables sont utilisés. L’évolution hors Oc soustrait d’abord les volumes Oc de chaque campagne. Le reste n’identifie pas le CIVL.
- **recolte_novembre** reprend les estimations départementales au 1er novembre, en millions d’hl toutes catégories. Les chiffres arrondis des quatre départements totalisent 11,06 millions contre 11,07 millions pour le bassin publié. Le calcul à deux départements utilise les valeurs affichées de 3,29 et 4,71.
- [bassin_septembre.csv](contexte/bassin_septembre.csv) reprend les niveaux lus sur le graphique de la page 2 du rapport du conseil de bassin du 30 novembre 2026. AOC, IGP et vins sans indication géographique (VSIG) sont des sorties commercialisables sur les douze mois achevés en septembre. Le total publié peut différer d’un hectolitre de la somme des trois chiffres affichés. Les calculs utilisent la somme AOC et IGP. Le champ territorial et les exclusions, dont les lies et la distillation, empêchent de raccorder cette série aux états 161 A.
- **indicateurs** conserve la période, le champ, l’unité et la référence de chaque donnée de contexte. Les mesures de distillation demandées ne sont pas assimilées à des volumes livrés. Les surfaces concernées par les paiements ne donnent pas directement une perte de récolte.

La table stock_codes fournit l’année, le fichier, le numéro de ligne, le libellé et le volume par code DGDDI. Les quatre inventaires représentent 44 couples code-année. Dans fiches, trois totaux sont masqués dès qu’un code manque. La variation exige deux totaux consécutifs renseignés. Les tables faugeres et stock_codes se recoupent.

## Comment distinguer les mois observés et estimés ?

Dans [mois_civils.csv](../outputs/mois_civils.csv), chaque ligne est définie par une série, une méthode et le mois de l’année. Les sept premiers mois de 2026 sont renseignés dans `observe_2026_hl`. Les cinq autres sont remplis uniquement dans `estime_2026_hl`. La colonne `prevu_2027_hl` donne les douze projections, en hl. Les observations absentes du fichier source ne sont jamais complétées avec des estimations pour évaluer un modèle.

La vue SQL `controle_calendrier` additionne les mois de trois calendriers. Le champ `decalage_hl` donne la différence entre le volume prévu pour l’année 2027 et celui de la campagne 2026-2027. Le mois de juillet appartient à la campagne qui s’achève, le mois d’août à la suivante.

## Comparer les erreurs de prévision

La table `performance` regroupe les erreurs par série, méthode, horizon et calendrier. Les [tableaux de résultats](../outputs/README.md) détaillent chaque comparaison. Les champs `wape` et `variation_pct` sont exprimés en pourcentage. La proportion `couverture` est comprise entre 0 et 1. La requête suivante compare les prévisions faites en fin de campagne pour les douze mois suivants.

```sql
SELECT serie, modele, n, ROUND(wape,2) AS erreur_pct
FROM selection_juillet
WHERE horizon=12 AND serie='Total'
ORDER BY wape
```

Dans `grille`, le champ `seuil_hl` indique le volume de sorties qui maintient le stock à son niveau de départ. La table `prospective` reprend les trois cas où la composition de la récolte et l’écart comptable sont médians. Dans `pont`, la campagne désigne l’année de récolte. Les 124 simulations de la table `scenarios` mesurent séparément l’effet d’une variation des sorties par segment.

## Vérifications complémentaires

| Nom SQLite et CSV | Contenu et unité |
| --- | --- |
| controle_national | 96 lignes départementales des états 161 A. Chaque numéro de ligne correspond à celui du classeur. La première ligne n’a pas de précédent et la cellule C119 de mars est vide. |
| comparaison_juillet | 250 cas, cinq par série, méthode et horizon. Gain en hl et gain moyen sur les quatre autres départs. |
| pont_categories | Six bilans par campagne et catégorie en hl. Les stocks sont ceux du 31 juillet de début et de fin de campagne. |
| seuils | Neuf couples rythme et composition. L’écart critique permet de conserver le stock de début à sorties fixées. Le seuil de sorties est calculé avec l’écart comptable médian. |
| scenarios_apparies | Neuf simulations sous les trois couples historiques, chacun associé aux trois rythmes de sortie. Il s’agit d’un sous-ensemble de la grille de 36 cas. |

Les fichiers CSV du projet utilisent le point décimal et la virgule comme séparateur. Les exports du tableau de bord utilisent la virgule décimale, le point-virgule entre colonnes et l’encodage UTF-8 avec marqueur pour Excel en français. Les dates conservent le format international année-mois-jour.

[Retour à l’observatoire](../README.md)
