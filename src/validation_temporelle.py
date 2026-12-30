"""Rejeu en temps statistique. Les transformations sont réestimées à chaque origine."""

from pathlib import Path
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.statespace.sarimax import SARIMAX
from previsions import lissage, ridge, SCALE

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
LOG = []


def save(df, name):
    df.to_csv(OUT / (name + ".csv"), index=False, float_format="%.7f")


def remplace2020(x):
    y = x.copy()
    for i in [46, 47]:
        y[i] = x[i - 36 : i : 12].mean()
    return y


def robuste(x):
    obj = STL(x, period=12, robust=True).fit()
    r = obj.resid
    med = np.median(r)
    seuil = 3.5 * 1.4826 * np.median(abs(r - med))
    return x - r + np.clip(r, med - seuil, med + seuil)


def ajuster_sarima(x, nom, indic):
    pulse = np.zeros(len(x))
    pulse[46:48] = 1.0
    with warnings.catch_warnings(record=True) as a:
        warnings.simplefilter("always")
        model = SARIMAX(
            x / SCALE,
            exog=pulse[:, None] if indic else None,
            order=(0, 1, 1),
            seasonal_order=(0, 1, 1, 12),
            trend="n",
        )
        fit = model.fit(disp=False, maxiter=300)
        if not fit.mle_retvals["converged"]:
            fit = model.fit(method="powell", maxiter=500, disp=False)
        LOG.extend([[nom, len(x), indic, str(w.message)] for w in a])
    if not fit.mle_retvals["converged"]:
        raise ValueError(f"Convergence {nom} {len(x)}")
    return fit


def ar(x, nom, indic, horizon):
    fit = ajuster_sarima(x, nom, indic)
    return fit.forecast(horizon, exog=np.zeros((horizon, 1)) if indic else None) * SCALE


def forecasts(x, nom, horizon=17):
    """Calcul en une seule passe. Les profils saisonniers se répètent après le mois 12."""
    return {
        "Naïf saisonnier": np.resize(x[-12:], horizon),
        "Lissage additif": lissage(x, horizon)[0],
        "Moyenne sur 3 ans": np.resize(x[-36:].reshape(3, 12).mean(0), horizon),
        "Lissage sans pic": lissage(remplace2020(x), horizon)[0],
        "Lissage robuste": lissage(robuste(x), horizon)[0],
        "SARIMA": ar(x, nom, False, horizon),
        "SARIMA intervention": ar(x, nom, True, horizon),
        "Ridge harmonique": ridge(x, horizon),
    }


def main():
    det = pd.read_csv(ROOT / "data/processed/ventilation.csv").query(
        "code_dept in (11,34)"
    )
    frame = det.pivot_table(
        index="date", columns="categorie", values="analyse_hl", aggfunc="sum"
    ).astype(float)
    frame["Total"] = frame.sum(axis=1)
    dates = pd.date_range("2016-08-01", periods=120, freq="MS")
    assert list(frame.index) == list(dates.strftime("%Y-%m-%d"))
    assert np.array_equal(
        frame.Total.values,
        pd.read_csv(ROOT / "data/processed/flux_ig.csv")
        .query("perimetre=='Principal'")
        .groupby("date")
        .ig_mois_hl.sum()
        .values,
    )
    rows = []
    paths = []
    long_paths = []
    audit = []
    for cat in frame:
        x = frame[cat].values
        for i in [46, 47]:
            audit.append(
                [
                    cat,
                    frame.index[i],
                    x[i],
                    remplace2020(x)[i],
                    robuste(x)[i],
                    x[i] - remplace2020(x)[i],
                ]
            )
    save(
        pd.DataFrame(
            audit,
            columns="serie date brut_hl moyenne3_hl robuste_hl surplus_hl".split(),
        ),
        "choc_2020",
    )
    for n in list(range(60, 115)) + [120]:
        if n % 12 == 0:
            print("Fin juillet", dates[n - 1].year, flush=True)
        origin = dates[n - 1] + pd.offsets.MonthEnd()
        fc = {cat: forecasts(frame[cat].values[:n], cat) for cat in frame}
        fc["Total"]["Somme des lissages"] = (
            fc["AOP"]["Lissage additif"] + fc["IGP"]["Lissage additif"]
        )
        for cat, models in fc.items():
            x = frame[cat].values
            for name, y in models.items():
                assert len(y) == 17 and np.isfinite(y).all() and min(y) > 0
                for j, u in enumerate(y, 1):
                    long_paths.append(
                        [
                            cat,
                            name,
                            origin,
                            j,
                            origin + pd.offsets.MonthEnd(j),
                            u,
                            x[n + j - 1] if n + j <= len(x) else np.nan,
                        ]
                    )
                    if j > 12 or (n + j > 120 and n < 120):
                        continue
                    paths.append(
                        [
                            cat,
                            name,
                            origin,
                            j,
                            origin + pd.offsets.MonthEnd(j),
                            u,
                            x[n + j - 1] if n < 120 else np.nan,
                        ]
                    )
                for h in (6, 12):
                    if n + h > 120 and n < 120:
                        continue
                    obs = x[n : n + h].sum() if n < 120 else np.nan
                    rows.append(
                        [
                            cat,
                            name,
                            origin,
                            h,
                            origin + pd.offsets.MonthEnd(h),
                            sum(y[:h]),
                            obs,
                        ]
                    )
    save(
        pd.DataFrame(
            long_paths,
            columns="serie modele origine pas fin prevu_hl observe_hl".split(),
        ),
        "trajectoires_longues",
    )
    save(
        pd.DataFrame(LOG, columns=["serie", "n", "indicatrice", "message"]),
        "estimation_sarima",
    )
    for data, step, title in [
        (rows, "horizon", "previsions_cumulees"),
        (paths, "pas", "previsions_mensuelles"),
    ]:
        t = pd.DataFrame(
            data,
            columns=[
                "serie",
                "modele",
                "origine",
                step,
                "fin",
                "prevu_hl",
                "observe_hl",
            ],
        )
        t["erreur_hl"] = t.prevu_hl - t.observe_hl
        # Ne calibrer que sur des prévisions arrivées à échéance, séparément par pas.
        t["n_cal"] = 0
        t["bas"] = np.nan
        t["haut"] = np.nan
        t["couvert"] = np.nan
        for _, g in t.groupby(["serie", "modele", step]):
            g = g.sort_values("origine")
            k = np.searchsorted(g.fin.values, g.origine.values, side="right")
            t.loc[g.index, "n_cal"] = k
            err = g.erreur_hl.values
            for r, nb in zip(g.itertuples(), k):
                if nb < 20:
                    continue
                hi, lo = r.prevu_hl - np.quantile(err[:nb], [0.1, 0.9])
                t.loc[r.Index, ["bas", "haut"]] = [lo, hi]
                if pd.notna(r.observe_hl):
                    t.loc[r.Index, "couvert"] = float(lo <= r.observe_hl <= hi)
        save(t, title)


if __name__ == "__main__":
    main()
