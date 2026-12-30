# Reproduire l’étude

Le dépôt contient les sources, la base SQLite et les résultats. Pour lire les [deux pages de synthèse](reports/note-economique.pdf) ou ouvrir le [tableau de bord](docs/index.html), aucune installation n’est nécessaire.

## Refaire les calculs

Depuis la racine du dépôt, créer un environnement Python 3.12. La première installation des [dépendances](requirements.txt) nécessite une connexion. La suite du calcul s’effectue en local.

### Windows avec PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduire.py
```

### macOS ou Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reproduire.py
```

Fermer au préalable les PDF et la base SQLite. Le programme remplace les résultats, les rapports et la définition Power BI. Conserver les éventuelles modifications personnelles dans une copie.

## Du fichier source aux résultats

1. [reproduire.py](reproduire.py) vérifie les empreintes des 21 fichiers des Douanes et des six tables de contexte. Le [dictionnaire](data/README.md) précise les règles d’extraction.
2. Les scripts reconstruisent les flux, rapprochent les stocks et les récoltes, réestiment les modèles sur dix-sept mois et évaluent les scénarios. Le script [calendrier.py](src/calendrier.py) sépare les périodes et teste la contribution des indicateurs de marché. Le [protocole](models/protocole.md) détaille les dates et les hypothèses.
3. [analyse.py](src/analyse.py) alimente [la base SQLite](data/observatoire.sqlite) et exécute les [requêtes SQL](sql/observatoire.sql). Les scripts suivants produisent le rapport Power BI, le tableau de bord, les trois PDF et les graphiques du dépôt.
4. Les tests vérifient les sources, les résultats et les supports de lecture. Pour les relancer seuls, exécuter `python -m unittest discover -s tests -v` dans l’environnement activé.

Sous VS Code, la tâche de compilation lance le même programme avec l’environnement `.venv`. Les cinq carnets Jupyter interrogent la base en lecture seule. Ils contiennent les résultats de leur exécution. Pour les recalculer, installer `ipykernel` dans cet environnement et sélectionner le noyau correspondant.

## Vérifier le calcul d’un mois

Ouvrir [05_Modeles.ipynb](notebooks/05_Modeles.ipynb) depuis la racine du dépôt ou le dossier des carnets. Le code regroupe les sorties départementales par mois, estime les neuf trajectoires du total et compare les 153 valeurs aux prévisions publiées. La tolérance de 0,01 hl s’applique avant arrondi. Le carnet recalcule aussi les erreurs des quatre années civiles à partir des seules observations antérieures à chaque départ.

Le script [parametres.py](src/parametres.py) enregistre les états du lissage, les paramètres SARIMA et les contributions de Ridge. Les [tests des équations](tests/test_equations.py) recomposent les résultats à partir des tables. Le script [rapports.py](src/rapports.py) produit l’étude et son [annexe autonome](reports/methodes-prevision.pdf) à partir des mêmes pages. Les équations sont tracées par [formules.py](src/formules.py), sans installation de LaTeX.

## Limites de la reproduction

Les calculs ont été testés sous Linux avec Python 3.12. Les dernières décimales des estimations peuvent varier selon la plateforme. L’historique court d’août 2016 à juillet 2026. Les cinq mois suivants sont estimés et les projections couvrent toute l’année 2027. La capture du tableau de bord illustre la vue Année 2027 à la date de l’étude. L’ajout d’une campagne demande de vérifier le format des sources, puis d’actualiser les périodes, les hypothèses et les commentaires.

Le texte utilise [DM Sans](src/fonts/dm-sans/OFL.txt) et [Lora](src/fonts/lora/OFL.txt). Les symboles mathématiques utilisent les polices STIX et DejaVu Sans distribuées avec Matplotlib.

[Retour à l’observatoire](README.md)
