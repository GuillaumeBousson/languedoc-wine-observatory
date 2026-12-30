"""Validation à origine glissante des volumes cumulés. Aucune variable future."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "complements"
LOG = []
SCALE = 100000.0


def ajuster_lissage(x):
    """Renvoie les états estimés sur les volumes divisés par SCALE."""
    fit = ExponentialSmoothing(
        x / SCALE,
        trend=None,
        seasonal="add",
        seasonal_periods=12,
        initialization_method="estimated",
    ).fit(optimized=True)
    if not fit.mle_retvals["success"]:
        raise RuntimeError(f"Lissage non convergé sur {len(x)} points")
    return fit


def lissage(x, horizon=12):
    fit = ajuster_lissage(x)
    return fit.forecast(horizon) * SCALE, fit.resid * SCALE


def variables(v, t):
    """Onze variables disponibles juste avant le mois t, numéroté à partir de zéro."""
    u = 2 * np.pi * t / 12
    return [
        v[t - 1],
        v[t - 2],
        v[t - 12],
        np.mean(v[t - 3 : t]),
        np.mean(v[t - 12 : t]),
        *[f(k * u) for k in (1, 2, 3) for f in (np.sin, np.cos)],
    ]


def ajuster_ridge(x):
    train = [variables(x, t) for t in range(12, len(x))]
    return make_pipeline(StandardScaler(), Ridge(alpha=10.0)).fit(train, x[12:])


def ridge(x, horizon=12):
    """Régression récursive. Les variables de retard sont reconstruites à chaque pas."""
    model = ajuster_ridge(x)
    v = list(x)
    for _ in range(horizon):
        v.append(model.predict([variables(v, len(v))])[0])
    return np.array(v[-horizon:])


def predictions(x, d11, d34):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fit = SARIMAX(
            x / SCALE, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12), trend="n"
        ).fit(disp=False, maxiter=300)
    LOG.extend([[len(x), str(w.message)] for w in caught])
    if not fit.mle_retvals["converged"]:
        raise RuntimeError("SARIMA non convergé")
    ets, res = lissage(x)
    result = {
        "Naïf saisonnier": x[-12:],
        "Moyenne sur 3 ans": x[-36:].reshape(3, 12).mean(0),
        "Lissage additif": ets,
        "SARIMA": fit.forecast(12) * SCALE,
        "Ridge harmonique": ridge(x),
        "Lissage sur 5 ans": lissage(x[-60:])[0],
        "Lissage par département": lissage(d11)[0] + lissage(d34)[0],
    }
    if (
        not np.isfinite(list(result.values())).all()
        or np.min(list(result.values())) < 0
    ):
        raise ValueError("Prévision invalide")
    return result, res, fit.resid * SCALE


def scores(d, nom):
    records = []
    for (model, h), g in d.groupby(["modele", "horizon"]):
        e = g.erreur_hl
        records.append(
            dict(
                periode=nom,
                modele=model,
                horizon=h,
                n=len(g),
                mae_hl=e.abs().mean(),
                rmse_hl=np.sqrt((e**2).mean()),
                mediane_hl=e.abs().median(),
                biais_hl=e.mean(),
                surestimations=int(e.gt(0).sum()),
                wape_pct=100 * e.abs().sum() / g.observe_hl.sum(),
                mase_mensuel=g.mase_mensuel.mean(),
                wape_mensuel_pct=100 * g.somme_absolue_hl.sum() / g.observe_hl.sum(),
            )
        )
    return pd.DataFrame(records)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / "data/processed/flux_ig.csv", parse_dates=["date"])
    mat = (
        df.pivot(index="date", columns="code_dept", values="ig_mois_hl")
        .sort_index()
        .astype(float)
    )
    assert mat.index.equals(pd.date_range("2016-08-01", periods=120, freq="MS"))
    x = mat[[11, 34]].sum(axis=1).to_numpy()
    rows = []
    months = []
    diagnostics = []
    for n in [*range(60, 115), 120]:
        orig = mat.index[n - 1] + pd.offsets.MonthEnd()
        fc, ets, ar = predictions(x[:n], mat[11].values[:n], mat[34].values[:n])
        if n == 120:
            for label, err in [("Lissage additif", ets), ("SARIMA", ar)]:
                # Retrait de deux cycles pour réduire l'effet d'initialisation.
                q = acorr_ljungbox(err[24:], lags=[12, 24], model_df=2, return_df=True)
                diagnostics.extend([[label, k, *v] for k, v in q.iterrows()])
        for name, f in fc.items():
            for i, y in enumerate(f):
                if n + i >= 120 and n != 120:
                    continue
                target = mat.index[0] + pd.DateOffset(months=n + i)
                months.append(
                    [orig, name, i + 1, target, y, x[n + i] if n + i < 120 else np.nan]
                )
            for h in (6, 12):
                if n + h > 120 and n != 120:
                    continue
                realized = x[n : n + h]
                actual = realized.sum() if n < 120 else np.nan
                pred = f[:h].sum()
                monthly_abs = np.abs(realized - f[:h]).sum() if n < 120 else np.nan
                scale = np.abs(x[12:n] - x[: n - 12]).mean()
                rows.append(
                    [
                        n,
                        orig,
                        name,
                        h,
                        orig + pd.offsets.MonthEnd(h),
                        pred,
                        actual,
                        pred - actual,
                        monthly_abs,
                        monthly_abs / (h * scale),
                    ]
                )
    r = pd.DataFrame(
        rows,
        columns=[
            "n_train",
            "origine",
            "modele",
            "horizon",
            "fin",
            "prevu_hl",
            "observe_hl",
            "erreur_hl",
            "somme_absolue_hl",
            "mase_mensuel",
        ],
    )
    m = pd.DataFrame(
        months, columns=["origine", "modele", "pas", "mois", "prevu_hl", "observe_hl"]
    )
    # Les erreurs de calibration doivent être connues à la date de prévision.
    for i, v in r.iterrows():
        past = r[
            (r.modele == v.modele) & (r.horizon == v.horizon) & (r.fin <= v.origine)
        ].erreur_hl
        r.loc[i, "n_calibration"] = len(past)
        if len(past) < 20:
            continue
        lo, hi = v.prevu_hl - past.quantile(0.9), v.prevu_hl - past.quantile(0.1)
        r.loc[i, ["borne_basse", "borne_haute"]] = [lo, hi]
        if v.n_train < 120:
            r.loc[i, "couvert"] = float(lo <= v.observe_hl <= hi)
    dev = r[r.n_train <= 96]
    observed = r[r.n_train < 120]
    stats = pd.concat(
        [
            scores(g, k)
            for k, g in [
                ("jusque_juillet_2024", dev),
                ("juillet", dev[dev.origine.dt.month == 7]),
                ("janvier", dev[dev.origine.dt.month == 1]),
                ("ensemble", observed),
                ("juillet_complet", observed[observed.origine.dt.month == 7]),
                ("janvier_complet", observed[observed.origine.dt.month == 1]),
                ("depuis_aout_2024", observed[observed.n_train > 96]),
            ]
        ],
        ignore_index=True,
    )
    interval = observed.dropna(subset=["couvert"]).copy()
    interval["largeur"] = interval.borne_haute - interval.borne_basse
    interval = (
        interval.groupby(["modele", "horizon"])
        .agg(
            n=("couvert", "size"),
            taux=("couvert", "mean"),
            largeur_hl=("largeur", "mean"),
        )
        .reset_index()
    )

    def save(table, file):
        table.to_csv(OUT / (file + ".csv"), index=False, float_format="%.6f")

    save(stats, "scores")
    save(interval, "couverture")
    save(observed, "validation")
    save(m[m.observe_hl.notna()], "trajectoires")
    save(m[m.observe_hl.isna()], "projection_mensuelle")
    save(r[r.n_train == 120], "projection")
    save(
        pd.DataFrame(diagnostics, columns=["modele", "retard", "Q", "pvaleur"]),
        "diagnostics",
    )
    save(pd.DataFrame(LOG, columns=["n_train", "avertissement"]), "journal_modeles")
    print(stats[stats.periode == "jusque_juillet_2024"].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
