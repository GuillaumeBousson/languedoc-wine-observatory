"""Diagnostic des prévisions. Incertitude conditionnelle au protocole choisi."""

import itertools
import numpy as np
import pandas as pd
from scipy.stats import norm, t
from validation_temporelle import OUT, ROOT, save, remplace2020
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.stats.diagnostic import breaks_cusumolsresid
import warnings


def tests(delta, h, rng):
    # Écart de pertes absolues. Bartlett, dénominateur n, sans correction de variance.
    n = len(delta)
    m = delta.mean()
    u = delta - m
    output = []
    for lag in sorted({h - 1, h, 2 * h - 1}):
        var = u @ u / n + 2 * sum(
            (1 - j / (lag + 1)) * (u[j:] @ u[:-j]) / n for j in range(1, lag + 1)
        )
        z = m / np.sqrt(var / n)
        hln = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
        output.append(
            [lag, z, 2 * norm.sf(abs(z)), z * hln, 2 * t.sf(abs(z * hln), n - 1)]
        )
    bands = []
    for block in (h, 2 * h):
        start = rng.integers(0, n, (5000, int(np.ceil(n / block))))
        idx = (start[:, :, None] + np.arange(block)) % n
        boot = delta[idx.reshape(5000, -1)[:, :n]].mean(axis=1)
        bands.extend(np.quantile(boot, [0.025, 0.975]))
    return output, bands


def segments(x, dates):
    """Régression à indicatrices mensuelles avec zéro, un ou deux sauts de niveau."""
    n = len(x)
    X = np.eye(12)[np.arange(n) % 12]
    for k in range(3):
        best = (float("inf"),)
        for cp in itertools.combinations(range(24, n - 23), k):
            if k == 2 and cp[1] - cp[0] < 24:
                continue
            design = np.column_stack([X] + [np.arange(n) >= c for c in cp])
            beta = np.linalg.lstsq(design, x, rcond=None)[0]
            res = x - design @ beta
            bic = n * np.log(res @ res / n) + (12 + 2 * k) * np.log(n)
            best = min(best, (bic, cp, beta[-k:] if k else []), key=lambda z: z[0])
        yield [
            k,
            best[0],
            *(list(dates[c] for c in best[1]) + [None] * (2 - k)),
            *(list(best[2]) + [None] * (2 - k)),
        ]


def main():
    data = pd.read_csv(OUT / "previsions_cumulees.csv")
    v = data.dropna(subset=["observe_hl"]).sort_values("origine")
    proj = data[data.observe_hl.isna()]
    rng = np.random.default_rng(20261230)
    summary = []
    bias = []
    inference = []
    nonover = []
    rang = []
    for (serie, h), g in v.groupby(["serie", "horizon"]):
        losses = g.pivot(index="origine", columns="modele", values="erreur_hl").abs()
        ranks = losses.rank(axis=1)
        for model in losses:
            rang.append(
                [
                    serie,
                    h,
                    model,
                    ranks[model].mean(),
                    int((ranks[model] == 1).sum()),
                    int((losses[model] < losses["Naïf saisonnier"]).sum()),
                ]
            )
            if model == "Naïf saisonnier":
                continue
            delta = (losses["Naïf saisonnier"] - losses[model]).values
            records, bands = tests(delta, h, rng)
            for vals in records:
                inference.append(
                    [serie, h, model, len(delta), delta.mean(), *vals, *bands]
                )
        for offset in range(h):
            for name in losses:
                gains = (
                    losses["Naïf saisonnier"].values[offset::h]
                    - losses[name].values[offset::h]
                )
                nonover.append(
                    [
                        serie,
                        h,
                        name,
                        offset,
                        losses.index[offset],
                        len(gains),
                        gains.mean(),
                    ]
                )
        for name, f in g.groupby("modele"):
            f = f.sort_values("origine")
            for label, idx in [
                ("Ensemble", np.ones(len(f), bool)),
                ("Juillet", f.origine.str[5:7] == "07"),
                ("Janvier", f.origine.str[5:7] == "01"),
                ("Depuis août 2024", f.origine > "2024-07-31"),
                ("Sans chevauchement", np.arange(len(f)) % h == 0),
            ]:
                subset = f[idx]
                e = subset.erreur_hl
                summary.append(
                    [
                        serie,
                        h,
                        name,
                        label,
                        len(e),
                        e.abs().mean(),
                        e.mean(),
                        np.sqrt(np.mean(e**2)),
                        100 * e.abs().sum() / subset.observe_hl.sum(),
                        int((e > 0).sum()),
                        int((e > 0).iloc[::-1].cumprod().sum()),
                        subset.couvert.count(),
                        subset.couvert.mean(),
                    ]
                )
            if name != "Lissage additif":
                continue
            for z in f.itertuples():
                past = f.loc[f.fin <= z.origine, "erreur_hl"].values
                if len(past) < 12:
                    continue
                bias.append(
                    [
                        serie,
                        h,
                        z.origine,
                        len(past),
                        z.observe_hl,
                        z.erreur_hl,
                        z.erreur_hl - past.mean(),
                        z.erreur_hl - past[-12:].mean(),
                        z.erreur_hl - np.median(past),
                    ]
                )
    save(
        pd.DataFrame(
            summary,
            columns="serie horizon modele groupe n mae biais rmse wape surestimations suite n_bandes couverture".split(),
        ),
        "performance",
    )
    save(
        pd.DataFrame(
            inference,
            columns="serie horizon modele n gain_hl retard z_hac p_hac dm_hln p_hln bloc_h_bas bloc_h_haut bloc_2h_bas bloc_2h_haut".split(),
        ),
        "comparaison",
    )
    save(
        pd.DataFrame(
            nonover,
            columns="serie horizon modele decalage premiere_origine n gain_moyen_hl".split(),
        ),
        "blocs_distincts",
    )
    save(
        pd.DataFrame(
            rang, columns="serie horizon modele rang_moyen premier bat_naif".split()
        ),
        "rangs",
    )
    err = pd.DataFrame(
        bias,
        columns="serie horizon origine n_cal observe_hl brut moyenne mobile12 mediane".split(),
    )
    save(err, "biais_historique")
    comp = []
    for (serie, h), g in err.groupby(["serie", "horizon"]):
        for label, sample in [
            ("Ensemble", g),
            ("Juillet", g[g.origine.str[5:7] == "07"]),
        ]:
            for method in ["brut", "moyenne", "mobile12", "mediane"]:
                e = sample[method]
                comp.append(
                    [
                        serie,
                        h,
                        label,
                        method,
                        len(e),
                        e.abs().mean(),
                        e.mean(),
                        int((e.abs() < sample.brut.abs()).sum()),
                    ]
                )
    save(
        pd.DataFrame(
            comp, columns="serie horizon groupe methode n mae biais ameliores".split()
        ),
        "corrections",
    )
    f = (
        pd.read_csv(ROOT / "data/processed/ventilation.csv")
        .query("code_dept in (11,34)")
        .pivot_table(
            index="date", columns="categorie", values="analyse_hl", aggfunc="sum"
        )
        .astype(float)
    )
    f["Total"] = f.sum(axis=1)
    breaks = []
    diag = []
    parts = []
    for serie in f:
        x = f[serie].values
        for label, y in [("Brut", x), ("Sans pic", remplace2020(x))]:
            for row in segments(y, f.index):
                breaks.append([serie, label, *row])
        comp = STL(x, period=12, robust=True).fit()
        for i, d in enumerate(f.index):
            parts.append(
                [
                    serie,
                    d,
                    x[i],
                    comp.trend[i],
                    comp.seasonal[i],
                    comp.resid[i],
                    comp.weights[i],
                ]
            )
        m = x.reshape(-1, 12)
        _, cp, _ = breaks_cusumolsresid((m - m.mean(axis=0)).ravel(), ddof=12)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            diag.append(
                [
                    serie,
                    adfuller(x)[1],
                    adfuller(x[12:] - x[:-12])[1],
                    kpss(x, nlags="auto")[1],
                    cp,
                ]
            )
    save(
        pd.DataFrame(
            breaks,
            columns="serie traitement nb_sauts bic date1 date2 saut1_hl saut2_hl".split(),
        ),
        "ruptures",
    )
    save(
        pd.DataFrame(
            diag, columns="serie adf_niveau adf_diff12 kpss_niveau_borne cusum".split()
        ),
        "series_tests",
    )
    save(
        pd.DataFrame(
            parts, columns="serie date hl tendance saison residu poids".split()
        ),
        "series_stl",
    )
    # Le total réconcilié est la somme des deux trajectoires. Les bandes sont estimées sur ses propres erreurs.
    save(proj[["serie", "modele", "horizon", "prevu_hl", "bas", "haut"]], "reperes")
    pm = pd.read_csv(OUT / "previsions_mensuelles.csv")
    save(pm[pm.observe_hl.isna()], "courbes")
    cov = (
        pm[pm.observe_hl.notna()]
        .groupby(["serie", "modele", "pas"])
        .couvert.agg(["count", "mean"])
        .reset_index()
    )
    save(cov, "couverture_mois")


if __name__ == "__main__":
    main()
