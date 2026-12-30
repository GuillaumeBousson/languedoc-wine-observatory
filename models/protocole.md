# Prévoir les sorties et tester des scénarios de stocks

[Étude économique](../reports/etude-viticole.pdf) · [Dictionnaire des données](../data/README.md) · [Tableaux de résultats](../outputs/README.md)

## Du volume observé à la prévision

La [fiche de calcul](../reports/methodes-prevision.pdf) reprend les pages 20 à 25 de l’étude. Le [carnet des modèles](../notebooks/05_Modeles.ipynb) réestime les trajectoires puis compare les erreurs sur les années civiles. On peut aussi contrôler les étapes à partir des [paramètres exportés](../outputs/README.md).

| Question | Pages de l’étude | Calcul en Python |
| --- | --- | --- |
| Quel mois sert de référence et quels mois additionner ? | 20 | [Prévisions mensuelles](../src/validation_temporelle.py) et [cumuls](../src/calendrier.py) |
| Comment le niveau et la saison déterminent-ils le volume d’août ? | 21 | [Lissage additif](../src/previsions.py) |
| Quelle influence ont juin et juillet 2020 ? | 22 et 23 | [Remplacement, décomposition robuste et SARIMA avec ou sans indicatrice](../src/validation_temporelle.py) |
| Comment prévoir septembre sans avoir observé août ? | 24 | [Ridge récursif](../src/previsions.py) |
| Comment calculer les scores et les fourchettes ? | 25 | [Évaluation par calendrier](../src/calendrier.py) et [tests indépendants des formules](../tests/test_equations.py) |

## Une prévision de campagne ou un suivi en cours d’année ?

Pour préparer une campagne, la comparaison utile porte sur les douze mois qui suivent chaque mois de juillet. Pour suivre l’activité en cours d’année, on peut aussi partir des autres mois. La distinction compte ici. Le classement des modèles change selon le calendrier retenu.

| Usage | Grandeur | Comparaison |
| --- | --- | --- |
| Préparer la campagne | Somme des sorties d’août à juillet | Cinq départs de juillet, avec les mêmes douze mois cibles pour toutes les méthodes |
| Suivre la campagne | Cumul glissant des six ou douze prochains mois | Toutes les dates possibles, puis résultats par calendrier |
| Estimer les mois manquants | Sorties d’août à décembre | Cinq fins d’année pour les modèles saisonniers, trois pour le signal du bassin |
| Prévoir l’année civile suivante | Douze mois à partir du sixième mois prévu | Quatre années complètes de 2022 à 2025 |
| Évaluer le risque de reconstitution des stocks | Stock à la production au 31 juillet 2027 sous hypothèses | Trois rythmes de sortie, trois compositions de récolte et quatre hypothèses de rapprochement |

Le champ statistique additionne les vins AOP et IGP des récoltants et négociants vinificateurs de l’Aude et de l’Hérault. La série principale utilise le flux entre deux cumuls de l’état 161 A. La ventilation de mars 2024 suppose les AOP exactes. La trajectoire totale ne dépend pas de cette répartition. Les trois jeux de modèles portent sur le total, les AOP et les IGP. Aucun total départemental ne permet de déduire une part de marché du CIVL.

## Calendrier des évaluations

La première estimation utilise les observations d’août 2016 à juillet 2021. Le modèle est ensuite réestimé chaque mois, en conservant tout l’historique disponible. Les valeurs à prévoir ne servent ni à estimer les paramètres du modèle, ni à normaliser les variables, ni à construire les bandes. Chaque méthode est confrontée aux mêmes réalisations. La grille retient les dates permettant une évaluation à six mois et la date de projection finale.

| Horizon | Première origine | Dernière origine évaluable | Départs | Départs en juillet |
| --- | --- | --- | ---: | ---: |
| 6 mois | Juillet 2021 | Janvier 2026 | 55 | 5 |
| 12 mois | Juillet 2021 | Juillet 2025 | 49 | 5 |

Huit méthodes communes et une somme de prévisions par catégorie donnent 25 combinaisons par horizon, soit 2 600 cumuls évalués et 50 projections finales. Les sous-groupes de scores se recoupent. Pour « Sans chevauchement », on avance de six ou douze mois depuis juillet 2021. Les autres points de départ figurent dans [blocs_distincts.csv](../outputs/blocs_distincts.csv). Le groupe « Depuis août 2024 » permet de voir comment les erreurs évoluent en fin de période. Cette période a été choisie après examen des résultats.

Le dernier mois statistique est juillet 2026. La trajectoire de campagne s’achève en juillet 2027 et celle de l’année civile en décembre 2027. La DGDDI a publié la campagne complète en septembre. Il s’agit d’un exercice rétrospectif sur séries consolidées. Les révisions et délais de publication ne peuvent pas être reproduits à partir d’une seule version des fichiers. Les informations de marché plus tardives alimentent la partie économique. Une comparaison distincte teste le signal du bassin et celui du vrac à la fin de chaque année documentée.

## Méthodes comparées

À chaque date, [le programme de validation](../src/validation_temporelle.py) estime huit modèles sur chacune des trois séries. Pour le total, une neuvième méthode additionne deux prévisions distinctes, l’une pour les AOP, l’autre pour les IGP.

| Méthode | Mise en œuvre |
| --- | --- |
| Naïf saisonnier | Répéter les douze derniers mois observés, dans l’ordre. |
| Moyenne sur 3 ans | Prendre la moyenne du même mois sur les trois dernières années. |
| Lissage additif | Lissage exponentiel à niveau et saisonnalité additive de période 12, sans tendance, avec état initial estimé. |
| Lissage sans pic | Remplacer uniquement juin et juillet 2020 de l’apprentissage par la moyenne du même mois de 2017 à 2019. Réestimer le lissage. |
| Lissage robuste | Décomposer la fenêtre d’apprentissage par STL robuste de période 12. Borner les résidus autour de leur médiane à 3,5 fois la déviation absolue médiane multipliée par 1,4826. Réassembler la série et réestimer le lissage. |
| SARIMA | Modèle (0,1,1) × (0,1,1) de période 12, sans constante. |
| SARIMA intervention | Même spécification avec une indicatrice commune à juin et juillet 2020, nulle pendant la projection. |
| Ridge harmonique | Régression standardisée, pénalité 10, retards 1, 2 et 12, moyennes des 3 et 12 derniers mois et trois paires sinus-cosinus. Les valeurs prédites entrent dans les retards aux pas suivants. |
| Somme des lissages | Pour le total uniquement, additionner les projections AOP et IGP. Recalculer les erreurs et les bandes sur cette somme. |

Les lissages et les SARIMA sont estimés en centaines de milliers d’hl puis remis à l’échelle. Le [journal](../outputs/estimation_sarima.csv) conserve les alertes, y compris les valeurs initiales remplacées. Pour le SARIMA avec intervention sur 104 mois d’AOP, la première optimisation échoue et la reprise par Powell converge. Le calcul s’arrête en l’absence de convergence finale.

Juin et juillet 2020 dépassent leur référence de 825 940 hl. Le chiffre de 266 709 hl distillés pour le Pays d’Oc concerne un champ différent. L’inclusion exacte de ces mouvements dans les sorties départementales reste à vérifier. Aucun de ces volumes n’est déduit des observations. Remplacer les deux mois est une analyse de sensibilité choisie après examen de l’historique. Une amélioration sur cet historique ne garantit pas la généralisation.

## Erreurs et incertitude

Pour chaque origine et chaque horizon, l’erreur signée est le cumul prévu diminué du cumul réalisé. Une erreur positive correspond à une surestimation. Le biais en est la moyenne, la MAE la moyenne des valeurs absolues et la RMSE la racine de la moyenne des carrés. Le WAPE vaut 100 fois la somme des erreurs absolues de cumul divisée par la somme des cumuls observés. Une erreur sur un mois peut être compensée le mois suivant dans un cumul.

### Intervalles empiriques

Pour une même série, méthode et échéance, seules les erreurs dont le dernier mois est atteint à l’origine courante sont admises. Après vingt erreurs, les quantiles empiriques 90 % et 10 % sont soustraits à la prévision pour obtenir respectivement les bornes basse et haute. La présence d’un biais peut placer la projection ponctuelle en dehors de cet intervalle. Les quantiles des trajectoires mensuelles ne s’additionnent pas. Sur le total, le lissage couvre 24 cumuls sur 30 à six mois et 13 sur 18 à douze mois, pour une cible indicative de 80 %. Ces cas se recouvrent. Les bornes ne constituent pas une garantie.

### Correction du biais

Avec au moins douze erreurs arrivées à échéance, tester la soustraction de la moyenne, de la médiane ou de la moyenne des douze dernières erreurs. Dans [biais_historique.csv](../outputs/biais_historique.csv), les colonnes de méthode contiennent les erreurs après correction, en hl. Les MAE sont comparées sur les mêmes dates.

| Total, en hl | Sans correction | Moyenne | Médiane | Douze dernières |
| --- | ---: | ---: | ---: | ---: |
| 6 mois, 38 cas | 163 957 | 198 993 | 225 472 | 206 873 |
| 12 mois, 26 cas | 410 032 | 334 706 | 311 926 | 519 474 |
| 12 mois, 3 départs en juillet | 262 144 | 413 371 | 475 281 | 641 852 |

La correction peut aider à douze mois en suivi glissant. Son application systématique aux départs de juillet serait mal étayée. La séquence de 24 surestimations du lissage concerne des origines mensuelles d’août 2023 à juillet 2025. Elle ne représente pas 24 campagnes.

### Comparaison des erreurs aux mêmes dates

Pour chaque origine, soustraire la perte absolue de la méthode à celle du naïf saisonnier. Un gain positif favorise la méthode. Le script [robustesse.py](../src/robustesse.py) produit trois diagnostics bilatéraux.

1. Statistique normale sur la moyenne du gain et variance de long terme de Newey-West, pondération de Bartlett et autocovariances divisées par n. Retards étudiés pour un horizon h de h−1, h et 2h−1.
2. Variante de Diebold-Mariano avec facteur de Harvey, Leybourne et Newbold égal à la racine de (n + 1 − 2h + h(h−1)/n)/n. La référence est une loi de Student à n−1 degrés de liberté.
3. Rééchantillonnage circulaire des gains par blocs de h puis 2h observations. Pour chaque tirage, concaténer les blocs et conserver n valeurs. Les centiles 2,5 et 97,5 des 5 000 moyennes donnent un intervalle indicatif. Graine 20261230. Les modèles ne sont pas réestimés à chaque tirage.

À douze mois pour le lissage additif, le gain moyen atteint 70 071 hl. À onze retards, les deux valeurs p sont 0,060 et 0,157. Le bootstrap par blocs de douze mois donne une borne basse légèrement positive. À six mois et cinq retards, les valeurs p sont 0,153 et 0,204. Avec si peu de campagnes, les approximations, le choix des retards et la comparaison de plusieurs méthodes influencent la conclusion. Aucun ajustement pour comparaisons multiples n’est appliqué. La préférence pour une méthode reste exploratoire.

### Influence des campagnes

Pour chaque méthode, horizon et série, [comparaison_juillet.csv](../outputs/comparaison_juillet.csv) reprend les cinq départs de juillet. Pour chaque départ, conserver les prévisions calculées en temps statistique et retirer sa perte de la moyenne. Cette mesure d’influence n’est ni une nouvelle validation croisée, ni un réapprentissage. Elle montre ici qu’à douze mois, pour le total, la moyenne des gains du lissage sur les quatre dates restantes s’étend de −70 729 à +106 795 hl.

## Saisonnalité et changements de niveau

La décomposition STL sur tout l’historique sert uniquement à la description. ADF teste la présence d’une racine unitaire, KPSS la stationnarité autour d’une constante. Pour le total, les valeurs p ADF sont de 0,619 en niveau et 0,024 après différence saisonnière. La valeur de 0,10 pour KPSS est une borne de la table. Le CUSUM sur les résidus après retrait des moyennes mensuelles est sensible à l’autocorrélation. Ces résultats ne suffisent pas à caractériser un mécanisme économique.

Pour chaque série brute puis sans pic, comparer zéro, un ou deux sauts de niveau avec douze effets mensuels communs et au moins 24 mois par segment. Chaque combinaison admissible est ajustée par moindres carrés. Le critère BIC vaut n × log(SCR/n) + (12 + 2k) × log(n), où SCR est la somme des carrés résiduels et k le nombre de sauts. Chaque rupture coûte un niveau et une date. La date affichée est le premier mois du nouveau régime. Sur le total, le second saut apparaît en mai 2024 dans les deux variantes. Cette recherche descriptive ne fournit ni preuve causale ni test formel de Bai-Perron.

## De la récolte au stock de fin de campagne

Au 1er novembre 2026, la DRAAF estime la récolte toutes catégories à 3,29 millions d’hl pour l’Aude et 4,71 pour l’Hérault. Pour chaque année 2023, 2024 et 2025, calculer dans chaque département la part AOP et IGP hors VSI et VCI dans le total déclaré en colonne U. Appliquer les deux proportions de la même année aux deux estimations 2026, puis additionner. Le minimum, la médiane et le maximum des trois résultats donnent 7,26, 7,33 et 7,45 millions d’hl. Il s’agit d’hypothèses de composition.

Pour les trois campagnes documentées, calculer R comme le stock final diminué du stock initial et de la production IG, augmenté des sorties. Les inventaires concernent la production, les sorties incluent aussi les négociants vinificateurs. R mélange notamment transferts, écarts de champ et changements de catégorie. Conserver ses valeurs minimale, médiane et maximale et ajouter une variante nulle. Ce dernier cas constitue une sensibilité, sans prétendre corriger les définitions.

### Solde simulé = stock initial + production IG estimée + R − sorties envisagées

Les sorties reprennent le dernier exercice et deux variantes fondées sur les quantiles 10 % et 90 % des neuf évolutions annuelles. La [grille](../outputs/grille.csv) croise les 36 combinaisons, sans leur attribuer de probabilités. Les prix et contrats de vrac, la distribution et l’export aident à examiner les hypothèses. Ils ne permettent pas d’estimer une élasticité des sorties sur ce champ. Les demandes de distillation et les aides à l’arrachage ne sont pas déduites automatiquement.

### Sensibilité du solde

Les trois valeurs historiques de R sont strictement positives. Avec les trois hypothèses de composition et les trois rythmes de sortie, les 27 cas fondés sur ces valeurs présentent un stock supérieur au stock de départ. Le plus petit écart est de +310 826 hl. Les neuf cas à R nul sont des tests distincts. Aucune fréquence ne mesure une probabilité. Lorsque la composition et le résiduel proviennent obligatoirement du même exercice, les neuf simulations correspondantes conservent ce signe. Le tableau [scenarios_apparies.csv](../outputs/scenarios_apparies.csv) permet de contrôler ce résultat.

### Deux seuils à distinguer

Pour une production IG P et des sorties Q fixées, le stock augmente si R dépasse Q − P. Avec Q stable et P médiane, ce seuil vaut +163 776 hl. À l’inverse, en maintenant P et R à leurs médianes, le seuil de sorties stabilisant le stock est P + R, soit 8 298 220 hl. La valeur de R ne se mesure définitivement qu’au moment du rapprochement des bilans. Ces seuils ne constituent pas des objectifs de vente.

## De juillet 2026 à décembre 2027

### Trois questions, une seule trajectoire mensuelle

Les [états 161](https://www.douane.gouv.fr/la-douane/opendata/mots-cles/droit-de-circulation) couvrent des campagnes d’août à juillet. Au 30 décembre 2026, le dernier fichier comparable identifié est celui de 2025-2026, publié le 25 septembre. J’utilise les volumes jusqu’en juillet pour projeter les dix-sept mois suivants. Le point de départ statistique est juillet, la date de l’étude est décembre.

| Calcul | Mois utilisés | Observations disponibles pour vérifier le calcul |
| --- | --- | --- |
| Fin de 2026 | Pas 1 à 5, août à décembre | Cinq fins d’année de 2021 à 2025 |
| Campagne 2026-2027 | Pas 1 à 12, août à juillet | Cinq campagnes complètes |
| Année 2027 | Pas 6 à 17, janvier à décembre | Quatre années complètes de 2022 à 2025 |

Pour chaque date de départ, [validation_temporelle.py](../src/validation_temporelle.py) estime le modèle une fois. Les mois prévus ne sont jamais réintroduits comme des données observées. La régression Ridge utilise ses prévisions pour calculer les retards suivants, sans réestimer les coefficients. La reconduction répète le dernier cycle de douze mois, même aux pas 13 à 17. Le lissage saisonnier sans tendance répète aussi son profil. Les méthodes dans lesquelles le niveau peut évoluer, comme le SARIMA, peuvent donner deux cumuls différents.

Le [calcul annuel](../src/calendrier.py) remplace août à décembre de la première campagne par les cinq mêmes mois de la suivante. L’égalité entre les deux totaux pour le lissage est une propriété du modèle. La [vue SQL](../sql/observatoire.sql) `controle_calendrier` vérifie cette identité depuis les lignes mensuelles. Les prévisions AOP et IGP sont estimées séparément. La somme peut différer du total prévu directement.

### Que vaut le signal de septembre ?

Le conseil de bassin a publié le 30 novembre des [sorties commercialisables sur douze mois à fin septembre](https://draaf.occitanie.agriculture.gouv.fr/IMG/pdf/cblr_presentation_interoc_30112026_vf.pdf#page=2). Je somme les rubriques AOC et IGP sur le territoire du document. La variation entre septembre 2025 et septembre 2026 vaut −6,72 %. Dix mois de ce dernier cumul sont déjà couverts par la série principale. Les deux sources diffèrent aussi par leur géographie et par les mouvements comptabilisés.

Je teste une règle simple. Le cumul départemental d’août à décembre de l’année précédente est multiplié par le rapport entre les deux derniers cumuls du bassin à fin septembre. La [série](../data/contexte/bassin_septembre.csv) fournit cinq niveaux, soit quatre variations dont trois associées à des résultats connus. Ces trois comparaisons utilisent l’historique affiché dans le document de novembre 2026. Les publications originelles de chaque année ne sont pas reconstituées.

| Estimation des cinq mois | Erreur absolue moyenne 2023–2025 | Estimation 2026 |
| --- | ---: | ---: |
| Lissage saisonnier | 99 074 hl | 2 484 716 hl |
| Variation du bassin appliquée aux deux départements | 120 344 hl | 2 393 329 hl |
| Reconduction | 155 748 hl | 2 565 832 hl |

La comparaison sur cinq fins d’année, sans exiger la présence du signal du bassin, donne l’avantage à la reconduction sur le lissage. Les effectifs et les périodes changent le classement. Je conserve les deux repères. La variation du bassin sert à mesurer la sensibilité de la comparaison annuelle.

Le [vrac IGP](https://draaf.occitanie.agriculture.gouv.fr/marche-vrac-des-vins-de-la-region-occitanie-donnees-actualisees-a345.html) donne un second test, limité aux IGP. La variation des contrats cumulés à la semaine 17 est calculée après addition des trois couleurs. Une seule fin d’année est vérifiable, celle de 2025. Les prix de novembre, les exportations et les ventes en grande distribution ne fournissent pas, dans les extraits retenus, assez de dates communes pour estimer et valider une relation prédictive. Les récoltes et les inventaires alimentent les scénarios de stocks. Ces derniers s’arrêtent au 31 juillet 2027, avant la récolte suivante.

### Fiabilité de la prévision annuelle

Le calcul utilise les mêmes 55 dates mensuelles de départ que l’exercice à six mois, plus la projection de juillet 2026. Les cumuls incomplets restent vides dans les scores. Pour une origine autre que juillet, les libellés de périodes désignent les mêmes pas de prévision, décalés dans le calendrier. Seul le filtre `groupe = 'Juillet'` restitue exactement les mois de l’année civile.

- Sur les 44 origines de juillet 2021 à février 2025, les pas 6 à 17 sont intégralement connus. Deux cumuls voisins ont onze mois en commun. Le WAPE du lissage atteint 6,19 %.
- Sur les quatre départs de juillet qui ciblent 2022 à 2025, ce WAPE monte à 7,74 %. La reconduction atteint 7,78 %. Le gain du lissage sur la reconduction change de signe dans trois des quatre calculs où l’on retire une année de la moyenne. Pour le départ de juillet 2025, seuls sept mois de l’année cible 2026 sont connus.
- Le calcul indicatif de 6,38 à 7,77 millions d’hl retranche à la prévision du lissage les quantiles 90 % et 10 % des 44 erreurs signées de cumul. Pour vérifier ce calcul dans le passé, il faut au moins vingt erreurs déjà arrivées à échéance à chaque origine. Huit cas satisfont ce critère et entrent dans la plage. Leur chevauchement et leur faible nombre empêchent d’attribuer une probabilité fiable à cette plage pour 2027.

La [fenêtre courte](../outputs/sensibilite_fenetre.csv) permet de remonter à 2020 en limitant l’apprentissage aux 36 mois précédant chaque juillet. Cette variante change à la fois la longueur de l’historique et les années testées. Le lissage devient instable, avec une erreur absolue moyenne de 1,58 million d’hl sur six ans, contre 0,59 million pour la reconduction. L’influence du pic de 2020 est particulièrement visible sur la projection de 2021. Je conserve la fenêtre croissante pour le calcul principal.

### Comment tester le sens de la variation ?

Pour chaque départ en juillet de l’année N, le dénominateur réunit les sept mois connus et les cinq estimations d’août à décembre. Le numérateur additionne les douze prévisions de N+1. Une fois les deux années entièrement observées, on compare ce taux à la variation effective. Le lissage projette une baisse sur les quatre années testées, y compris en 2023 où les sorties progressent. L’écart absolu moyen atteint 5,28 points.

Pour isoler l’effet du dénominateur en 2026, je fixe la prévision 2027 à 7 338 542 hl et j’en retranche les 4 923 116 hl connus à fin juillet. Le seuil obtenu, **2 415 426 hl**, désigne les sorties de fin 2026 qui rendraient les deux années égales. Il répond à une autre question que le seuil de 8 298 220 hl nécessaire pour stabiliser les stocks en fin de campagne sous les hypothèses médianes. Une mise à jour des données nécessitera aussi de réestimer la prévision de 2027.

## Comment évaluer la prévision une fois les volumes connus ?

Le premier contrôle portera sur août à décembre 2026. Un second point de comparaison sera le cumul complet d’août 2026 à janvier 2027. S’il sort de la fourchette de 2,82 à 3,35 millions d’hl, il faudra examiner les retards de déclaration, les mouvements non commerciaux et les reclassements.

Pour une évaluation en temps réel, il faudra dater et conserver les prévisions avant de connaître les volumes, puis comparer les premières déclarations aux chiffres révisés. Un suivi par dénomination nécessiterait aussi des séries mensuelles par produit, couleur et type de mouvement, ainsi que l’échéancier des contrats et les stocks réservés.

[Retour à l’observatoire](../README.md)
