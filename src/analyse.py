"""Diagnostic rétrospectif uniquement. Ces variables ne sont pas injectées dans les prévisions."""

import sqlite3
import warnings
from pathlib import Path

import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import breaks_cusumolsresid
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, adfuller, kpss, pacf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DATA = ROOT / "data/processed"


def export(table, name):
    table.to_csv(OUT / (name + ".csv"), index=False, float_format="%.7f")


def main():
    df = pd.read_csv(DATA / "flux_ig.csv", parse_dates=["date"])
    s = df[df.perimetre == "Principal"].groupby("date").ig_mois_hl.sum().sort_index()
    res = STL(s, period=12, robust=True).fit()
    a = pd.DataFrame(
        {
            "date": s.index,
            "hl": s.values,
            "tendance": res.trend.values,
            "saison": res.seasonal.values,
            "residu": res.resid.values,
            "poids": res.weights.values,
        }
    )
    a["moyenne_mobile_12"] = a.hl.rolling(12).mean()
    a["mois"] = a.date.dt.month
    a["rang"] = (a.mois - 8) % 12 + 1
    a["base_100"] = a.hl / a.hl.iloc[:12].mean() * 100
    export(a, "decomposition")
    export(
        a.groupby(["rang", "mois"])
        .hl.agg(["mean", "median", "min", "max", "std"])
        .reset_index(),
        "saisonnalite",
    )
    rows = []
    lags = []
    for label, z in [("niveau", s), ("difference_12", s.diff(12).dropna())]:
        adf = adfuller(z, regression="c", autolag="AIC", result_object=False)
        with warnings.catch_warnings(record=True) as wrn:
            warnings.simplefilter("always")
            kp = kpss(z, regression="c", nlags="auto")
        rows.append(
            [label, len(z), adf[0], adf[1], adf[2], kp[0], kp[1], kp[2], bool(wrn)]
        )
        lags.extend(
            [
                [label, i, u, v]
                for i, (u, v) in enumerate(
                    zip(acf(z, nlags=24), pacf(z, nlags=24, method="ywm"))
                )
            ]
        )
    export(
        pd.DataFrame(
            rows,
            columns=[
                "serie",
                "n",
                "adf",
                "p_adf",
                "retards_adf",
                "kpss",
                "p_kpss",
                "retards_kpss",
                "p_kpss_bornee",
            ],
        ),
        "stationnarite",
    )
    export(
        pd.DataFrame(lags, columns=["serie", "retard", "acf", "pacf"]), "correlations"
    )
    # Test de stabilité exploratoire d'un modèle à effets mensuels sans tendance.
    X = pd.get_dummies(s.index.month, dtype=float).values
    e = sm.OLS(s.values, X).fit().resid
    stat, p, _ = breaks_cusumolsresid(e, ddof=12)
    export(
        pd.DataFrame(
            [
                {
                    "statistique": stat,
                    "pvaleur": p,
                    "hypothese": "Moyennes mensuelles stables",
                }
            ]
        ),
        "cusum",
    )
    # Le scénario modifie le bilan observé et non la prévision ni ses bornes.
    detail = pd.read_csv(DATA / "ventilation.csv")
    detail = detail[
        (detail.code_dept.isin([11, 34])) & (detail.campagne == "2025-2026")
    ]
    base = detail.analyse_hl.sum()
    scen = []
    for (name, cat), g in detail.groupby(["departement", "categorie"]):
        vol = g.analyse_hl.sum()
        for shock in range(-15, 16):
            delta = vol * shock / 100
            scen.append(
                [name, cat, shock, vol, base, delta, base + delta, 100 * delta / base]
            )
    export(
        pd.DataFrame(
            scen,
            columns=[
                "departement",
                "categorie",
                "choc_pct",
                "segment_hl",
                "base_hl",
                "ecart_hl",
                "total_hl",
                "effet_pct",
            ],
        ),
        "scenarios",
    )
    path = ROOT / "data" / "observatoire.sqlite"
    tmp = path.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    for f in [
        *(ROOT / "data/contexte").glob("*.csv"),
        *DATA.glob("*.csv"),
        *OUT.glob("*.csv"),
        *(OUT / "complements").glob("*.csv"),
        ROOT / "data/sources.csv",
    ]:
        if f.stem in ("mensuel", "contributions", "geographie", "disponibilites"):
            continue
        frame = pd.read_csv(f, dtype={"code_dept": str, "code_produit": str})
        frame.to_sql(f.stem, con, index=False)
    con.executescript((ROOT / "sql/observatoire.sql").read_text(encoding="utf-8"))
    for table in ("mensuel", "contributions", "geographie", "disponibilites"):
        export(pd.read_sql_query("SELECT * FROM " + table + " ORDER BY 1", con), table)
    assert con.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    con.close()
    tmp.replace(path)


if __name__ == "__main__":
    main()
