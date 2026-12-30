"""Construit le projet PBIP et ses tables autonomes à partir des CSV de l'étude."""

import base64
import csv
import json
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi"
REP = OUT / "Vignes.Report"
SEM = OUT / "Vignes.SemanticModel"
DEF = REP / "definition"
URL = "https://developer.microsoft.com/json-schemas/fabric/"
tables = []
order = []
measures = set()


def write(path, data, schema=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    obj = {"$schema": URL + schema + "/schema.json", **data} if schema else data
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def add(name, source, cols, nums, metrics, filtre=None):
    data = ROOT / "outputs" / (source + ".csv")
    if not data.exists():
        data = ROOT / "data/processed" / (source + ".csv")
    with data.open(encoding="utf-8") as f:
        rows = [
            [r[k] or None for k in cols]
            for r in csv.DictReader(f)
            if not filtre or filtre(r)
        ]
    names = list(cols.values())
    types = ["number" if k in nums else "text" for k in cols]
    raw = json.dumps(rows, ensure_ascii=False).encode()
    binary = base64.b64encode(zlib.compress(raw)[2:-4]).decode()
    assert json.loads(zlib.decompress(base64.b64decode(binary), -15)) == rows
    conv = ", ".join('{"' + n + '", type ' + t + "}" for n, t in zip(names, types))
    labels = "{" + ", ".join(json.dumps(n, ensure_ascii=False) for n in names) + "}"
    query = [
        "let",
        '    Lignes = Json.Document(Binary.Decompress(Binary.FromText("'
        + binary
        + '", BinaryEncoding.Base64), Compression.Deflate)),',
        "    Source = Table.FromRows(Lignes, " + labels + "),",
        "    Types = Table.TransformColumnTypes(Source, {" + conv + '}, "en-US")',
        "in",
        "    Types",
    ]
    columns = [
        dict(
            name=n,
            dataType="double" if t == "number" else "string",
            sourceColumn=n,
            summarizeBy="none",
        )
        for n, t in zip(names, types)
    ]
    measures.update((name, k) for k in metrics)
    tables.append(
        dict(
            name=name,
            columns=columns,
            measures=[
                dict(name=k, expression=e, formatString=fmt)
                for k, (e, fmt) in metrics.items()
            ],
            partitions=[
                dict(name=name, mode="import", source=dict(type="m", expression=query))
            ],
        )
    )


def data():
    val = "#,0;-#,0;0"
    pct = "0.00%;-0.00%;0.00%"
    add(
        "Bilan",
        "contributions",
        dict(
            campagne="Campagne",
            departement="Département",
            categorie="Catégorie",
            volume_hl="Volume",
            precedent_hl="Avant",
            ecart_hl="Ecart",
        ),
        ["volume_hl", "precedent_hl", "ecart_hl"],
        {
            "Sorties hl": ("SUM(Bilan[Volume])", val),
            "Écart hl": ("SUM(Bilan[Ecart])", val),
            "Variation": ("DIVIDE([Écart hl], SUM(Bilan[Avant]))", pct),
        },
    )
    add(
        "Stock",
        "disponibilites",
        dict(
            date_stock="Inventaire",
            categorie="Catégorie",
            couleur="Couleur",
            stock_hl="Stock",
        ),
        ["stock_hl"],
        {"Stock hl": ("IF(HASONEVALUE(Stock[Inventaire]), SUM(Stock[Stock]))", val)},
    )
    add(
        "Faugeres",
        "faugeres",
        dict(date_stock="Inventaire", couleur="Couleur", stock_hl="Quantité"),
        ["stock_hl"],
        {
            "Faugères hl": (
                "IF(HASONEVALUE(Faugeres[Inventaire]), SUM(Faugeres[Quantité]))",
                val,
            )
        },
    )
    add(
        "Scores",
        "performance",
        dict(
            serie="Série",
            groupe="Départs",
            modele="Méthode",
            horizon="Mois",
            n="Cas",
            mae="MAE",
            biais="Biais",
            wape="WAPE",
        ),
        ["n", "mae", "biais", "wape"],
        {
            "Erreur absolue hl": ("SELECTEDVALUE(Scores[MAE])", val),
            "Biais hl": ("SELECTEDVALUE(Scores[Biais])", val),
            "Erreur relative": ("DIVIDE(SELECTEDVALUE(Scores[WAPE]),100)", pct),
        },
        lambda r: r["groupe"] in ["Ensemble", "Juillet"],
    )
    add(
        "Projection",
        "reperes",
        dict(
            serie="Série",
            modele="Méthode",
            horizon="Mois",
            prevu_hl="Valeur",
            bas="Bas",
            haut="Haut",
        ),
        ["prevu_hl", "bas", "haut"],
        {
            n: ("SELECTEDVALUE(Projection[" + col + "])", val)
            for n, col in [
                ("Cumul prévu hl", "Valeur"),
                ("Borne basse", "Bas"),
                ("Borne haute", "Haut"),
            ]
        },
    )
    add(
        "Produits",
        "fiches",
        dict(
            produit="Produit",
            famille="Famille",
            annee="Année",
            publics="Chiffrés",
            n="Codes",
            stock_hl="Stock",
            variation_pct="Évolution",
        ),
        ["stock_hl", "variation_pct"],
        {
            "Stock sélection": ("SELECTEDVALUE(Produits[Stock])", val),
            "Variation annuelle": (
                "DIVIDE(SELECTEDVALUE(Produits[Évolution]),100)",
                pct,
            ),
        },
    )
    add(
        "Marche",
        "point_marche",
        dict(
            couleur="Couleur",
            contrats_pct="Volume",
            prix_nov_pct="Prix",
            part_oc_pct="Oc",
        ),
        ["contrats_pct", "prix_nov_pct", "part_oc_pct"],
        {
            n: ("DIVIDE(SELECTEDVALUE(Marche[" + col + "]),100)", pct)
            for n, col in [
                ("Volume S17", "Volume"),
                ("Prix novembre", "Prix"),
                ("Part Oc", "Oc"),
            ]
        },
    )
    add(
        "Pression",
        "grille",
        dict(
            scenario="Scénario",
            offre="Offre",
            ajustement="Résiduel",
            production_hl="Production",
            residuel_hl="Ajustement",
            sorties_hl="Volume",
            solde_hl="Solde",
            ecart_hl="Écart",
        ),
        ["production_hl", "residuel_hl", "sorties_hl", "solde_hl", "ecart_hl"],
        {
            n: ("SELECTEDVALUE(Pression[" + col + "])", val)
            for n, col in [
                ("Production IG hl", "Production"),
                ("Écart comptable hl", "Ajustement"),
                ("Sorties simulées hl", "Volume"),
                ("Solde hl", "Solde"),
                ("Variation stock hl", "Écart"),
            ]
        },
    )
    add(
        "Erreurs",
        "previsions_cumulees",
        dict(origine="Origine", erreur_hl="Écart"),
        ["erreur_hl"],
        {"Erreur signée": ("SELECTEDVALUE(Erreurs[Écart])", val)},
        lambda r: (
            r["serie"] == "Total"
            and r["modele"] == "Lissage additif"
            and r["horizon"] == "12"
            and bool(r["observe_hl"])
        ),
    )
    add(
        "Corrections",
        "corrections",
        dict(
            serie="Série",
            groupe="Départs",
            methode="Correction",
            horizon="Mois",
            n="Cas",
            mae="MAE",
            biais="Biais",
        ),
        ["mae", "biais"],
        {
            "MAE corrigée": ("SELECTEDVALUE(Corrections[MAE])", val),
            "Biais résiduel": ("SELECTEDVALUE(Corrections[Biais])", val),
        },
    )
    add(
        "Alertes",
        "alertes",
        dict(
            date="Mois",
            departement="Département",
            statut="Contrôle",
            fichier="Fichier",
            ligne="Ligne",
            ecart_total_hl="Écart total",
        ),
        ["ecart_total_hl"],
        {
            "Écart au total hl": ("SUM(Alertes[Écart total])", val),
            "Lignes à vérifier": ("COUNTROWS(Alertes)", val),
        },
    )
    add(
        "Sensibilite",
        "scenarios",
        dict(
            departement="Département",
            categorie="Catégorie",
            choc_pct="Choc en %",
            total_hl="Total",
            ecart_hl="Impact",
        ),
        ["choc_pct", "total_hl", "ecart_hl"],
        {
            "Total simulé hl": ("SELECTEDVALUE(Sensibilite[Total])", val),
            "Effet hl": ("SELECTEDVALUE(Sensibilite[Impact])", val),
        },
        lambda r: int(r["choc_pct"]) % 5 == 0,
    )
    add(
        "Juillet",
        "comparaison_juillet",
        dict(
            origine="Départ",
            observe_hl="Réalisé",
            naif_hl="Naïf",
            prevu_hl="Lissé",
            gain_hl="Gain",
            gain_sans_cette_date_hl="Sauf",
        ),
        ["observe_hl", "naif_hl", "prevu_hl", "gain_hl", "gain_sans_cette_date_hl"],
        {
            n: ("SELECTEDVALUE(Juillet[" + col + "])", val)
            for n, col in [
                ("Réalisé hl", "Réalisé"),
                ("Naïf hl", "Naïf"),
                ("Lissage hl", "Lissé"),
                ("Gain annuel hl", "Gain"),
                ("Gain moyen sans ce départ", "Sauf"),
            ]
        },
        lambda r: (
            r["serie"] == "Total"
            and r["horizon"] == "12"
            and r["modele"] == "Lissage additif"
        ),
    )
    add(
        "Seuils",
        "seuils",
        dict(
            scenario="Rythme",
            sorties_hl="Sorties",
            min_solde_hl="Bas",
            med_solde_hl="Médian",
            max_solde_hl="Haut",
            solde_si_zero_hl="Stress",
            ecart_critique_hl="Bascule",
        ),
        [
            "sorties_hl",
            "min_solde_hl",
            "med_solde_hl",
            "max_solde_hl",
            "solde_si_zero_hl",
            "ecart_critique_hl",
        ],
        {
            n: ("SELECTEDVALUE(Seuils[" + col + "])", val)
            for n, col in [
                ("Sorties hl simulées", "Sorties"),
                ("Stock bas hl", "Bas"),
                ("Stock médian hl", "Médian"),
                ("Stock haut hl", "Haut"),
                ("Test écart nul hl", "Stress"),
                ("Écart de stabilité hl", "Bascule"),
            ]
        },
        lambda r: r["offre"] == "Médian",
    )
    add(
        "Calendrier",
        "perspectives_annuelles",
        dict(
            serie="Série",
            modele="Méthode",
            fin_2026_hl="Fin 2026",
            jan_juil_2027_hl="Début 2027",
            fin_2027_hl="Fin 2027",
            campagne_hl="Campagne",
            annee_2027_hl="Année",
            evolution_estimee_pct="Variation",
        ),
        [
            "fin_2026_hl",
            "jan_juil_2027_hl",
            "fin_2027_hl",
            "campagne_hl",
            "annee_2027_hl",
            "evolution_estimee_pct",
        ],
        {
            **{
                k + " hl": ("SELECTEDVALUE(Calendrier[" + v + "])", val)
                for k, v in [
                    ("Août–déc. 26", "Fin 2026"),
                    ("Janv.–juil. 27", "Début 2027"),
                    ("Août–déc. 27", "Fin 2027"),
                    ("Campagne 26/27", "Campagne"),
                    ("Année 2027", "Année"),
                ]
            },
            "Sur 2026 estimé": (
                "DIVIDE(SELECTEDVALUE(Calendrier[Variation]),100)",
                pct,
            ),
        },
        lambda r: r["serie"] == "Total",
    )
    add(
        "TestsAnnuels",
        "scores_calendrier",
        dict(
            modele="Méthode",
            mae_hl="MAE",
            biais_hl="Biais",
            wape_pct="WAPE",
            surestimations="Excès",
        ),
        ["mae_hl", "biais_hl", "wape_pct", "surestimations"],
        {
            "Erreur moyenne absolue hl": ("SELECTEDVALUE(TestsAnnuels[MAE])", val),
            "Biais civil hl": ("SELECTEDVALUE(TestsAnnuels[Biais])", val),
            "WAPE civil": ("DIVIDE(SELECTEDVALUE(TestsAnnuels[WAPE]),100)", pct),
            "Surestimations sur 4": ("SELECTEDVALUE(TestsAnnuels[Excès])", val),
        },
        lambda r: (
            r["serie"] == "Total"
            and r["periode"] == "Année civile"
            and r["groupe"] == "Juillet"
        ),
    )
    add(
        "Conjoncture",
        "test_conjoncture",
        dict(
            annee="Année",
            taux_pct="Taux",
            reconduction_hl="Base",
            lissage_hl="Lissé",
            transfert_hl="Test",
            observe_hl="Résultat",
        ),
        ["taux_pct", "reconduction_hl", "lissage_hl", "transfert_hl", "observe_hl"],
        {
            **{
                k + " hl": ("SELECTEDVALUE(Conjoncture[" + v + "])", val)
                for k, v in [
                    ("Même période N−1", "Base"),
                    ("Estimation lissée", "Lissé"),
                    ("Test bassin", "Test"),
                    ("Volume observé", "Résultat"),
                ]
            },
            "Bassin sur douze mois": (
                "DIVIDE(SELECTEDVALUE(Conjoncture[Taux]),100)",
                pct,
            ),
        },
        lambda r: r["serie"] == "Total",
    )
    write(
        SEM / "model.bim",
        dict(
            name="Vignes",
            compatibilityLevel=1600,
            model=dict(
                culture="fr-FR",
                sourceQueryCulture="fr-FR",
                defaultPowerBIDataSourceVersion="powerBI_V3",
                tables=tables,
                annotations=[
                    dict(
                        name="PBI_QueryOrder",
                        value=json.dumps([t["name"] for t in tables]),
                    )
                ],
            ),
        ),
    )
    write(
        SEM / "definition.pbism",
        {"version": "1.0", "settings": {}},
        "item/semanticModel/definitionProperties/1.0.0",
    )


def page(title):
    global folder, count
    count = 0
    key = f"{len(order) + 1:020x}"
    order.append(key)
    folder = DEF / "pages" / key
    write(
        folder / "page.json",
        dict(
            name=key,
            displayName=title,
            displayOption="FitToPage",
            height=720,
            width=1280,
        ),
        "item/report/definition/page/2.0.0",
    )


def visual(kind, title, tab, x, y, w, h, **roles):
    global count
    count += 1
    key = f"{len(order) * 100 + count:020x}"
    state = {}
    for role, fields in roles.items():
        projs = []
        for f in fields.split("|"):
            typ = "Measure" if (tab, f) in measures else "Column"
            assert typ == "Measure" or f in {
                col["name"] for t in tables if t["name"] == tab for col in t["columns"]
            }
            field = {typ: dict(Expression=dict(SourceRef=dict(Entity=tab)), Property=f)}
            projs.append(dict(field=field, queryRef=tab + "." + f, nativeQueryRef=f))
        state[role] = dict(projections=projs)

    def prop(v):
        return {"expr": {"Literal": {"Value": v}}}

    props = {
        "show": prop("true"),
        "text": prop("'" + title.replace("'", "''") + "'"),
        "fontColor": {"solid": {"color": prop("'#77213E'")}},
    }
    obj = {"title": [{"properties": props}]}
    v = dict(visualType=kind, query=dict(queryState=state), visualContainerObjects=obj)
    write(
        folder / "visuals" / key / "visual.json",
        dict(
            name=key,
            position=dict(x=x, y=y, z=count, width=w, height=h, tabOrder=count),
            visual=v,
        ),
        "item/report/definition/visualContainer/2.1.0",
    )


def main():
    data()
    write(
        OUT / "Vignes.pbip",
        dict(
            version="1.0",
            artifacts=[dict(report=dict(path="Vignes.Report"))],
            settings=dict(enableAutoRecovery=True),
        ),
        "pbip/pbipProperties/1.0.0",
    )
    write(
        REP / "definition.pbir",
        dict(
            version="4.0",
            datasetReference=dict(byPath=dict(path="../Vignes.SemanticModel")),
        ),
        "item/report/definitionProperties/2.0.0",
    )
    write(
        DEF / "version.json",
        {"version": "2.0.0"},
        "item/report/definition/versionMetadata/1.0.0",
    )
    write(
        DEF / "report.json",
        dict(
            themeCollection=dict(
                baseTheme=dict(
                    name="CY24SU06",
                    reportVersionAtImport="5.55",
                    type="SharedResources",
                )
            )
        ),
        "item/report/definition/report/2.0.0",
    )
    page("01   Bilan des sorties")
    visual(
        "lineChart",
        "Sorties par campagne  •  Aude et Hérault  /  DGDDI, états 161 A",
        "Bilan",
        18,
        12,
        930,
        330,
        Category="Campagne",
        Y="Sorties hl",
        Series="Département",
    )
    visual("slicer", "Catégorie", "Bilan", 970, 12, 290, 148, Values="Catégorie")
    visual("slicer", "Département", "Bilan", 970, 172, 290, 170, Values="Département")
    visual(
        "tableEx",
        "Détail en hl  •  IGP de mars 2024 reconstituées sous hypothèse",
        "Bilan",
        18,
        354,
        1242,
        350,
        Values="Campagne|Département|Catégorie|Sorties hl|Écart hl|Variation",
    )
    page("02   Stocks et couleurs")
    visual(
        "clusteredColumnChart",
        "Inventaire à la production au 31 juillet  •  Aude et Hérault",
        "Stock",
        18,
        12,
        940,
        334,
        Category="Inventaire",
        Series="Couleur",
        Y="Stock hl",
    )
    visual(
        "slicer",
        "Catégorie du graphique supérieur",
        "Stock",
        975,
        12,
        283,
        334,
        Values="Catégorie",
    )
    visual(
        "clusteredColumnChart",
        "Faugères  •  Trois codes AOP en hl  /  DGDDI",
        "Faugeres",
        18,
        364,
        748,
        334,
        Category="Inventaire",
        Series="Couleur",
        Y="Faugères hl",
    )
    visual(
        "tableEx",
        "Faugères par couleur",
        "Faugeres",
        790,
        364,
        468,
        334,
        Values="Inventaire|Couleur|Faugères hl",
    )
    page("03   Prévisions")
    visual(
        "tableEx",
        "Comparaison sur toutes les dates et sur les cinq départs de juillet",
        "Scores",
        18,
        10,
        1240,
        335,
        Values="Série|Départs|Méthode|Mois|Cas|Erreur absolue hl|Biais hl|Erreur relative",
    )
    visual(
        "tableEx",
        "Projections depuis juillet 2026  •  Plages historiques indicatives, en hl",
        "Projection",
        18,
        364,
        1240,
        341,
        Values="Série|Méthode|Mois|Cumul prévu hl|Borne basse|Borne haute",
    )
    page("04   Qualité")
    visual("slicer", "Département", "Alertes", 18, 15, 330, 245, Values="Département")
    visual(
        "clusteredBarChart",
        "Anomalies de rapprochement  •  DGDDI",
        "Alertes",
        366,
        15,
        892,
        245,
        Category="Mois",
        Y="Lignes à vérifier",
    )
    visual(
        "tableEx",
        "Somme des postes moins total publié  •  Champ IG isolé par différence de cumuls",
        "Alertes",
        18,
        280,
        1240,
        420,
        Values="Mois|Département|Contrôle|Écart au total hl|Fichier|Ligne",
    )
    page("05   Sensibilité par segment")
    for i, k in enumerate(["Département", "Catégorie", "Choc en %"]):
        visual("slicer", k, "Sensibilite", 20 + 420 * i, 12, 398, 218, Values=k)
    visual(
        "tableEx",
        "Volume simulé à partir du bilan 2025-2026  •  Un choc par ligne, autres segments constants",
        "Sensibilite",
        20,
        244,
        1230,
        450,
        Values="Département|Catégorie|Choc en %|Effet hl|Total simulé hl",
    )
    page("06   Produits et marchés")
    visual(
        "slicer",
        "Sélection de codes • stocks",
        "Produits",
        18,
        16,
        270,
        352,
        Values="Produit",
    )
    visual(
        "tableEx",
        "Stocks à la production au 31 juillet • total masqué si une ligne est confidentielle",
        "Produits",
        310,
        16,
        950,
        352,
        Values="Famille|Produit|Année|Chiffrés|Codes|Stock sélection|Variation annuelle",
    )
    visual(
        "tableEx",
        "Vrac IGP ex-LR • variation annuelle des contrats et des prix, part IGP Oc dans le volume à 17 semaines",
        "Marche",
        18,
        385,
        1242,
        305,
        Values="Couleur|Volume S17|Prix novembre|Part Oc",
    )
    page("07   Scénarios de campagne")
    visual(
        "slicer",
        "Production IG • choisir un niveau",
        "Pression",
        18,
        14,
        380,
        195,
        Values="Offre",
    )
    visual(
        "slicer",
        "Écart comptable • tester Zéro puis Médian",
        "Pression",
        420,
        14,
        390,
        195,
        Values="Résiduel",
    )
    visual(
        "slicer",
        "Hypothèse de sorties",
        "Pression",
        830,
        14,
        430,
        195,
        Values="Scénario",
    )
    visual(
        "tableEx",
        "Aude et Hérault • solde indicatif en hl, hors prévision officielle",
        "Pression",
        18,
        225,
        1242,
        474,
        Values="Scénario|Offre|Résiduel|Production IG hl|Écart comptable hl|Sorties simulées hl|Solde hl|Variation stock hl",
    )
    page("08   Biais du lissage")
    visual(
        "clusteredColumnChart",
        "Erreur annuelle • ensemble AOP et IGP • prévu moins réalisé par date de départ",
        "Erreurs",
        18,
        12,
        1242,
        310,
        Category="Origine",
        Y="Erreur signée",
    )
    visual(
        "tableEx",
        "Corrections • après 12 erreurs échues • comparaison avec la ligne brut sur les mêmes dates",
        "Corrections",
        18,
        341,
        1242,
        358,
        Values="Série|Départs|Mois|Correction|Cas|MAE corrigée|Biais résiduel",
    )
    page("09   Décision de campagne")
    visual(
        "tableEx",
        "Cinq départs de juillet • un gain positif favorise le lissage additif face au naïf (total AOP et IGP à 12 mois)",
        "Juillet",
        18,
        16,
        1242,
        330,
        Values="Départ|Réalisé hl|Naïf hl|Lissage hl|Gain annuel hl|Gain moyen sans ce départ",
    )
    visual(
        "tableEx",
        "Production IG médiane • trois écarts historiques et test séparé à zéro • stock initial de 3 195 062 hl",
        "Seuils",
        18,
        363,
        1242,
        340,
        Values="Rythme|Sorties hl simulées|Stock bas hl|Stock médian hl|Stock haut hl|Test écart nul hl|Écart de stabilité hl",
    )
    page("10   Fin 2026 et année 2027")
    visual(
        "tableEx",
        "Août à décembre • appliquer le taux du bassin à l’année précédente reste un test • 2026 encore inconnu",
        "Conjoncture",
        18,
        10,
        1242,
        170,
        Values="Année|Bassin sur douze mois|Même période N−1 hl|Estimation lissée hl|Test bassin hl|Volume observé hl",
    )
    visual(
        "tableEx",
        "AOP et IGP • les deux calendriers ont sept mois en commun • sorties observées jusqu’en juillet 2026",
        "Calendrier",
        18,
        190,
        1242,
        252,
        Values="Méthode|Août–déc. 26 hl|Janv.–juil. 27 hl|Août–déc. 27 hl|Campagne 26/27 hl|Année 2027 hl|Sur 2026 estimé",
    )
    visual(
        "tableEx",
        "Prévisions annuelles • erreurs sur 2022 à 2025 avec données arrêtées au mois de juillet précédent",
        "TestsAnnuels",
        18,
        452,
        1242,
        258,
        Values="Méthode|Erreur moyenne absolue hl|Biais civil hl|WAPE civil|Surestimations sur 4",
    )
    write(
        DEF / "pages/pages.json",
        dict(pageOrder=order, activePageName=order[0]),
        "item/report/definition/pagesMetadata/1.0.0",
    )
    write(
        OUT / "Languedoc.json",
        dict(
            name="Languedoc",
            dataColors=["#79243F", "#14695C", "#C89445", "#784472", "#314354"],
            background="#FFFFFF",
            foreground="#242C31",
            tableAccent="#79243F",
        ),
    )


if __name__ == "__main__":
    main()
