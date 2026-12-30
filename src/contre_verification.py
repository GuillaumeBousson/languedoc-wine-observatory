"""Relecture des états nationaux et tests de sensibilité, hors ajustement des modèles."""

from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

RACINE = Path(__file__).resolve().parents[1]
OUT = RACINE / "outputs"
DATA = RACINE / "data"


def lire(nom, dossier=OUT):
    return pd.read_csv(dossier / (nom + ".csv"))


def ecrire(df, nom):
    df.to_csv(OUT / (nom + ".csv"), index=False, float_format="%.8f")


def feuille(annee, nom):
    wb = load_workbook(DATA / "raw" / f"{annee}.xlsx", read_only=True, data_only=True)
    try:
        s = wb[f"Etat 161A {nom} {annee + 1}"]
        assert [s[x].value for x in ["B21", "C21", "D21", "E21", "G22", "H22"]] == [
            "AOP",
            "IGP",
            "ANTERIEURS",
            "TOTAL",
            "ANTERIEURS",
            "TOTAL",
        ]
        return pd.DataFrame(
            s.iter_rows(min_row=24, max_row=119, max_col=11, values_only=True),
            index=pd.RangeIndex(24, 120, name="ligne"),
            columns=list("ABCDEFGHIJK"),
        )
    finally:
        wb.close()


def etats():
    mars = feuille(2023, "Mars")
    avril = feuille(2024, "Avril")
    mai = feuille(2024, "Mai")
    assert avril.A.equals(mai.A) and mars.A.equals(mai.A)
    assert mars.A.is_unique
    z = pd.DataFrame(index=mars.index)
    z["departement"] = mars.A
    z["igp_mars_publie_hl"] = mars.C
    z["igp_mars_implicite_hl"] = mars.E - mars.D - mars.B
    z["igp_ligne_precedente_hl"] = mars.C.shift(1)
    z["sans_ig_avril_publie_hl"] = avril.F
    z["sans_ig_mai_publie_hl"] = mai.F
    z["sans_ig_mai_implicite_hl"] = mai.H - mai.G
    assert (mars.E - mars.D == mars.I - mars.F).all()
    assert (mars.C.shift(1).iloc[1:] == z.igp_mars_implicite_hl.iloc[1:]).all()
    assert (avril.F == mai.F).all() and (mai.B + mai.C == mai.E - mai.D).all()
    assert (mai.I - (mai.B + mai.C) == mai.H - mai.G).all()
    assert (avril.F == avril.H - avril.G).all()
    ecrire(z.reset_index(), "controle_national")


def juillet():
    cas = lire("previsions_cumulees").dropna(subset=["observe_hl"])
    cas = cas.loc[cas.origine.str.endswith("-07-31")].copy()
    cles = ["serie", "horizon", "origine"]
    temoin = cas.loc[cas.modele == "Naïf saisonnier", cles + ["prevu_hl"]].rename(
        columns={"prevu_hl": "naif_hl"}
    )
    cas = cas.merge(temoin, on=cles, validate="many_to_one")
    cas["gain_hl"] = (cas.naif_hl - cas.observe_hl).abs() - cas.erreur_hl.abs()
    groupes = cas.groupby(["serie", "horizon", "modele"])["gain_hl"]
    assert groupes.size().eq(5).all()
    cas["gain_sans_cette_date_hl"] = (groupes.transform("sum") - cas.gain_hl) / 4
    ecrire(
        cas[
            cles
            + [
                "modele",
                "fin",
                "observe_hl",
                "naif_hl",
                "prevu_hl",
                "erreur_hl",
                "gain_hl",
                "gain_sans_cette_date_hl",
            ]
        ],
        "comparaison_juillet",
    )


def bilans():
    p = (
        lire("production", DATA / "processed")
        .query("code_dept in (11,34)")
        .groupby(["annee", "categorie"])
        .production_hl.sum()
    )
    s = (
        lire("stocks_production", DATA / "processed")
        .query("code_dept in (11,34)")
        .copy()
    )
    s["annee"] = s.date_stock.str[:4].astype(int)
    st = s.groupby(["annee", "categorie"]).stock_hl.sum()
    v = lire("segments")
    v["annee"] = v.campagne.str[:4].astype(int)
    flux = v.set_index(["annee", "categorie"]).analyse_hl
    d = p.rename("production_hl").reset_index()
    d["debut_hl"] = [st.loc[y, c] for y, c in zip(d.annee, d.categorie)]
    d["fin_hl"] = [st.loc[y + 1, c] for y, c in zip(d.annee, d.categorie)]
    d["sorties_hl"] = [flux.loc[y, c] for y, c in zip(d.annee, d.categorie)]
    d["residuel_hl"] = d.fin_hl - d.debut_hl - d.production_hl + d.sorties_hl
    ecrire(d, "pont_categories")
    g = lire("grille")
    base = lire("pont").sort_values("campagne").sorties_hl.iloc[-1]
    result = []
    for (scenario, offre), bloc in g.groupby(["scenario", "offre"], sort=False):
        repere = bloc.loc[bloc.ajustement == "Médian"].iloc[0]
        hist = bloc[bloc.ajustement != "Zéro"]
        result.append(
            dict(
                scenario=scenario,
                offre=offre,
                variation_pct=repere.variation_pct,
                sorties_hl=repere.sorties_hl,
                production_hl=repere.production_hl,
                ecart_critique_hl=repere.sorties_hl - repere.production_hl,
                min_solde_hl=hist.solde_hl.min(),
                med_solde_hl=repere.solde_hl,
                max_solde_hl=hist.solde_hl.max(),
                solde_si_zero_hl=bloc.loc[bloc.ajustement == "Zéro", "solde_hl"].item(),
                seuil_sorties_hl=repere.seuil_hl,
                seuil_sorties_pct=100 * (repere.seuil_hl / base - 1),
            )
        )
    ecrire(pd.DataFrame(result), "seuils")
    # Conserver le couple composition / résiduel issu de chaque même campagne.
    lignes = []
    for j in lire("pont").itertuples():
        for r in lire("prospective").itertuples():
            ecart = j.proxy_2026_hl + j.residuel_hl - r.sorties_hl
            lignes.append(
                [
                    j.campagne,
                    r.scenario,
                    j.proxy_2026_hl,
                    j.residuel_hl,
                    r.sorties_hl,
                    r.debut_hl + ecart,
                    ecart,
                ]
            )
    ecrire(
        pd.DataFrame(
            lignes,
            columns=[
                "annee_reference",
                "scenario",
                "production_hl",
                "residuel_hl",
                "sorties_hl",
                "solde_hl",
                "ecart_hl",
            ],
        ),
        "scenarios_apparies",
    )


if __name__ == "__main__":
    etats()
    juillet()
    bilans()
