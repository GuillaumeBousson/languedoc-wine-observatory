"""Séparer la fin d'année à estimer, la campagne et l'année civile suivante."""

import numpy as np
import pandas as pd
from previsions import lissage
from validation_temporelle import ROOT, OUT, save

CUT = pd.Timestamp("2026-07-31")
KEY = ["serie", "modele", "origine"]
LIS = "Lissage additif"
NAIF = "Naïf saisonnier"
# Les bornes sont inclusives. Les deux années se chevauchent sur sept mois.
PERIODES = {
    "Août à décembre N": (1, 5),
    "Janvier à juillet": (6, 12),
    "Août à décembre": (13, 17),
    "Campagne": (1, 12),
    "Année civile": (6, 17),
}


def cumuls(paths):
    rows = []
    for period, (a, b) in PERIODES.items():
        subset = paths.loc[paths.pas.between(a, b)]
        sums = subset.groupby(KEY, as_index=False).agg(
            debut=("fin", "min"),
            fin=("fin", "max"),
            prevu_hl=("prevu_hl", "sum"),
            observe_hl=("observe_hl", "sum"),
            n_obs=("observe_hl", "count"),
            n=("pas", "size"),
        )
        assert sums.n.eq(b - a + 1).all()
        sums.loc[sums.n_obs != sums.n, "observe_hl"] = np.nan
        sums["erreur_hl"] = sums.prevu_hl - sums.observe_hl
        sums["periode"] = period
        sums["premier_pas"] = a
        sums["dernier_pas"] = b
        rows.append(sums)
    return pd.concat(rows, ignore_index=True)


def comparer(c):
    records = []
    for (serie, periode, modele), g in c.groupby(["serie", "periode", "modele"]):
        training = g.dropna(subset=["observe_hl"]).sort_values("origine")
        final = g.loc[g.origine.eq(CUT)].iloc[0]
        for group, d in [
            ("Juillet", training.loc[training.origine.dt.month.eq(7)]),
            ("Toutes dates", training),
        ]:
            e = d.erreur_hl
            # Transposer les erreurs du cumul exact. Aucune somme de quantiles mensuels.
            rec = dict(
                serie=serie,
                modele=modele,
                periode=periode,
                groupe=group,
                n=len(e),
                mae_hl=e.abs().mean(),
                biais_hl=e.mean(),
                wape_pct=100 * e.abs().sum() / d.observe_hl.sum(),
                prevu_hl=final.prevu_hl,
                surestimations=(e > 0).sum(),
            )
            if group == "Toutes dates":
                rec.update(
                    bas_hl=final.prevu_hl - e.quantile(0.9),
                    haut_hl=final.prevu_hl - e.quantile(0.1),
                )
                couverts = []
                for z in d.itertuples():
                    past = d.loc[d.fin.le(z.origine), "erreur_hl"]
                    if len(past) >= 20:
                        q10, q90 = np.quantile(past, [0.1, 0.9])
                        couverts.append(q10 <= z.erreur_hl <= q90)
                rec.update(n_bandes=len(couverts), couverts=sum(couverts))
            records.append(rec)
    return pd.DataFrame(records)


def fenetre_courte():
    x = (
        pd.read_csv(ROOT / "data/processed/flux_ig.csv")
        .query("perimetre=='Principal'")
        .groupby("date")
        .ig_mois_hl.sum()
        .to_numpy(float)
    )
    rows = []
    # Une fenêtre constante de trois ans, y compris pour les années les plus anciennes.
    for n in range(36, 121, 12):
        if n + 17 > len(x) and n != 120:
            continue
        obs = x[n + 5 : n + 17].sum() if n + 17 <= len(x) else np.nan
        for model, pred in [
            (LIS, lissage(x[n - 36 : n], 17)[0]),
            (NAIF, np.resize(x[n - 12 : n], 17)),
        ]:
            rows.append(
                [2017 + n // 12, model, pred[5:17].sum(), obs, pred[5:17].sum() - obs]
            )
    return pd.DataFrame(
        rows, columns="annee_cible modele prevu_hl observe_hl erreur_hl".split()
    )


def conjoncture(c):
    source = pd.read_csv(ROOT / "data/contexte/bassin_septembre.csv")
    source["ig_hl"] = source.aoc_hl + source.igp_hl
    source["arrondi_hl"] = source.ig_hl + source.vsig_hl - source.total_publie_hl
    assert source.arrondi_hl.abs().max() <= 1
    for cat in ("ig", "igp", "aoc", "vsig"):
        source[cat + "_pct"] = 100 * source[cat + "_hl"].pct_change()
    save(source, "bassin_evolution")
    # Les ratios et coefficients sont fixés, sans ajustement sur les observations futures.
    v = pd.read_csv(ROOT / "data/contexte/vrac_source.csv").query(
        "serie=='Contrats IGP' and rang==17"
    )
    assert len(v) == 3
    weekly = (
        pd.Series({y: v["c" + str(y)].sum() for y in range(2024, 2027)}).pct_change()
        * 100
    )
    sel = c.loc[(c.origine.dt.month == 7) & c.periode.eq("Août à décembre N")]
    rows = []
    for serie, ind, variations in [
        ("Total", "Bassin AOC + IGP", source.set_index("annee").ig_pct),
        ("IGP", "Contrats IGP à S17", weekly),
    ]:
        for year, pct in variations.dropna().items():
            f = sel.loc[(sel.origine.dt.year == year) & sel.serie.eq(serie)].set_index(
                "modele"
            )
            base = f.loc[NAIF, "prevu_hl"]
            obs = f.loc[NAIF, "observe_hl"]
            lis = f.loc[LIS, "prevu_hl"]
            test = base * (1 + pct / 100)
            rows.append(
                [
                    year,
                    serie,
                    ind,
                    pct,
                    base,
                    lis,
                    test,
                    obs,
                    base - obs,
                    lis - obs,
                    test - obs,
                ]
            )
    d = pd.DataFrame(
        rows,
        columns="annee serie indicateur taux_pct reconduction_hl lissage_hl transfert_hl observe_hl erreur_naif_hl erreur_lissage_hl erreur_transfert_hl".split(),
    )
    save(d, "test_conjoncture")


def comparer_annees(c, paths):
    # Le numérateur est prédit en juillet N. La base N est elle-même partiellement estimée.
    obs = pd.read_csv(ROOT / "data/processed/ventilation.csv").query(
        "code_dept in (11,34)"
    )
    frame = obs.pivot_table(
        index="date", columns="categorie", values="analyse_hl", aggfunc="sum"
    )
    frame["Total"] = frame.sum(axis=1)
    frame.index = pd.to_datetime(frame.index)
    m = []
    for (serie, model), g in paths[paths.origine == CUT].groupby(["serie", "modele"]):
        v = g.set_index("pas").prevu_hl
        for month in range(1, 13):
            m.append(
                [
                    serie,
                    model,
                    month,
                    frame.at[pd.Timestamp(2025, month, 1), serie],
                    frame.at[pd.Timestamp(2026, month, 1), serie]
                    if month <= 7
                    else np.nan,
                    v[month - 7] if month > 7 else np.nan,
                    v[month + 5],
                    "2026-2027" if month <= 7 else "2027-2028",
                ]
            )
    save(
        pd.DataFrame(
            m,
            columns="serie modele mois observe_2025_hl observe_2026_hl estime_2026_hl prevu_2027_hl campagne_2027".split(),
        ),
        "mois_civils",
    )
    z = c[(c.serie == "Total") & (c.origine.dt.month == 7)]
    earlier = z[z.periode == "Août à décembre N"].set_index(["origine", "modele"])
    civil = z[z.periode == "Année civile"].copy()
    out = []
    for row in civil.itertuples():
        year = row.origine.year
        ref = earlier.loc[(row.origine, row.modele)]
        known = frame.loc[f"{year}-01" : f"{year}-07", "Total"].sum()
        base = known + ref.prevu_hl
        actual = known + ref.observe_hl
        out.append(
            [
                year + 1,
                row.modele,
                base,
                row.prevu_hl,
                100 * (row.prevu_hl / base - 1),
                actual,
                row.observe_hl,
                100 * (row.observe_hl / actual - 1),
                row.prevu_hl - known,
            ]
        )
    df = pd.DataFrame(
        out,
        columns="annee modele base_estimee_hl prevision_hl variation_estimee_pct base_observee_hl observe_hl variation_observee_pct seuil_fin_annee_hl".split(),
    )
    df["ecart_points"] = df.variation_estimee_pct - df.variation_observee_pct
    save(df, "variations_civiles")
    j = civil.dropna(subset=["observe_hl"]).copy()
    naive = j.query("modele=='Naïf saisonnier'").set_index("origine").erreur_hl.abs()
    j["gain_hl"] = j.origine.map(naive) - j.erreur_hl.abs()
    j["gain_sans_hl"] = (j.groupby("modele").gain_hl.transform("sum") - j.gain_hl) / (
        len(naive) - 1
    )
    save(j, "influence_civile")


def main():
    all_path = pd.read_csv(
        OUT / "trajectoires_longues.csv", parse_dates=["origine", "fin"]
    )
    assert all_path.groupby(KEY).pas.nunique().eq(17).all()
    assert all_path.observe_hl.isna().eq(all_path.fin.gt(CUT)).all()
    c = cumuls(all_path)
    save(c, "cumuls_calendrier")
    july = c[c.origine.dt.month == 7].copy()
    save(july, "historique_juillet")
    scores = comparer(c)
    save(scores, "scores_calendrier")
    comparer_annees(c, all_path)
    conjoncture(c)
    save(fenetre_courte(), "sensibilite_fenetre")
    p = all_path[all_path.origine.eq(CUT)].copy()
    p["phase"] = np.select(
        [p.pas <= 5, p.pas <= 12],
        ["Estimation 2026", "Fin de campagne"],
        default="Campagne suivante",
    )
    p["annee"] = p.fin.dt.year
    p["mois"] = p.fin.dt.month
    save(p, "perspectives_mensuelles")
    # Janvier à juillet sont communs aux calculs de campagne et d'année civile.
    wide = scores[scores.groupe.eq("Juillet")].pivot(
        index=["serie", "modele"], columns="periode", values="prevu_hl"
    )
    wide = wide.rename(
        columns={
            "Août à décembre N": "fin_2026_hl",
            "Janvier à juillet": "jan_juil_2027_hl",
            "Août à décembre": "fin_2027_hl",
            "Campagne": "campagne_hl",
            "Année civile": "annee_2027_hl",
        }
    ).reset_index()
    h = (
        pd.read_csv(ROOT / "data/processed/ventilation.csv")
        .query("code_dept in (11,34) and date>='2026-01-01'")
        .groupby("categorie")
        .analyse_hl.sum()
    )
    h["Total"] = h.sum()
    wide["jan_juil_2026_hl"] = wide.serie.map(h)
    wide["annee_2026_estimee_hl"] = wide.jan_juil_2026_hl + wide.fin_2026_hl
    wide["evolution_estimee_pct"] = 100 * (
        wide.annee_2027_hl / wide.annee_2026_estimee_hl - 1
    )
    save(wide, "perspectives_annuelles")


if __name__ == "__main__":
    main()
