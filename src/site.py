"""Assemble une page autonome utilisable sur disque ou dans GitHub Pages."""

import json
from shutil import copyfile
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parents[1]


def main():
    dossier = root / "docs"
    dossier.mkdir(exist_ok=True)
    (dossier / ".nojekyll").touch()
    for nom in (
        "note-economique.pdf",
        "etude-viticole.pdf",
        "methodes-prevision.pdf",
        "figures/sorties-2027.png",
    ):
        copyfile(root / "reports" / nom, dossier / Path(nom).name)
    data = {}
    for name in [
        "etats_lissage",
        "coefficients_sarima",
        "mois_civils",
        "perspectives_annuelles",
        "scores_calendrier",
        "test_conjoncture",
        "bassin_evolution",
        "perspectives_mensuelles",
        "historique_juillet",
        "controle_national",
        "seuils",
        "comparaison_juillet",
        "pont_categories",
        "flux_ig",
        "contributions",
        "mensuel",
        "geographie",
        "disponibilites",
        "performance",
        "point_marche",
        "grille",
        "stock_codes",
        "fiches",
        "comparaison",
        "ruptures",
        "corrections",
        "series_stl",
        "courbes",
        "reperes",
        "indicateurs",
        "references",
        "referentiel",
        "bilan_11_34",
        "alertes",
        "faugeres",
        "production",
    ]:
        f = root / "outputs" / f"{name}.csv"
        if not f.exists():
            f = root / "data/processed" / f"{name}.csv"
        if not f.exists():
            f = root / "data/contexte" / f"{name}.csv"
        df = pd.read_csv(f)
        data[name] = json.loads(
            df.to_json(orient="records", double_precision=5, force_ascii=False)
        )
    ridge = pd.read_csv(root / "outputs/detail_ridge.csv")
    data["termes_ridge"] = json.loads(
        ridge[ridge.pas.isin([1, 6])].to_json(
            orient="records", double_precision=8, force_ascii=False
        )
    )
    e = pd.read_csv(root / "outputs/previsions_cumulees.csv")
    data["erreurs"] = json.loads(
        e[(e.modele == "Lissage additif") & e.observe_hl.notna()].to_json(
            orient="records", double_precision=5, force_ascii=False
        )
    )
    tpl = (root / "src/interface.html").read_text(encoding="utf-8")
    tpl = tpl.replace(
        "/*NAVIGATION*/", (root / "src/navigation.js").read_text(encoding="utf-8")
    )
    tpl = tpl.replace("/*VUES*/", (root / "src/vues.js").read_text(encoding="utf-8"))
    tpl = tpl.replace(
        "/*CALENDRIER*/", (root / "src/calendrier.js").read_text(encoding="utf-8")
    )
    (root / "docs/index.html").write_text(
        tpl.replace(
            "/*DONNEES*/",
            "const D="
            + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            + ";",
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
