"""Études de produits, repères économiques et scénarios d'écoulement."""

from pathlib import Path
import pandas as pd
import numpy as np
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DATA = ROOT / "data/processed"
C = ROOT / "data/contexte"


def save(t, name):
    t.to_csv(OUT / (name + ".csv"), index=False, float_format="%.8f")


def produits():
    codes = {
        "Faugères": ["1B515", "1R515", "1S515"],
        "Vallée du Paradis": ["3B925", "3R925", "3S925"],
        "Pays Cathare": ["3B964", "3R964", "3S964"],
        "Picpoul de Pinet": ["1B512"],
        "Muscat de Lunel": ["1B182N"],
    }
    ref = [
        (
            nom,
            code,
            "AOP" if code[0] == "1" else "IGP",
            dict(B="Blanc", R="Rouge", S="Rosé")[code[1]],
            "PER",
        )
        for nom, c in codes.items()
        for code in c
    ]
    ref = pd.DataFrame(ref, columns=["produit", "code", "famille", "couleur", "source"])
    save(ref, "perimetre")
    denom = pd.read_csv(C / "denominations.csv")
    assert denom.produit.is_unique and denom.interprofession.eq("CIVL").sum() == 35
    assert set(codes).issubset(denom.loc[denom.interprofession.eq("CIVL"), "produit"])
    liste = denom.merge(
        ref.groupby("produit")
        .code.apply(lambda x: " / ".join(x))
        .rename("codes_suivis"),
        on="produit",
        how="left",
        validate="one_to_one",
    )
    assert liste.codes_suivis.notna().sum() == 5
    save(liste, "referentiel")
    rows = []
    for year in range(2023, 2027):
        src = f"produits_{year}.xlsx"
        w = load_workbook(ROOT / "data/raw" / src, read_only=True, data_only=True)
        for i, row in enumerate(w.worksheets[0].values, 1):
            code = str(row[1]).strip()
            if code not in ref.code.values:
                continue
            val = row[3]
            assert isinstance(val, (float, int)) or "confidentialis" in str(val)
            rows.append(
                [
                    year,
                    code,
                    row[2],
                    round(val, 2) if isinstance(val, (float, int)) else np.nan,
                    src,
                    i,
                ]
            )
        w.close()
    obs = ref.merge(
        pd.DataFrame(
            rows, columns=["annee", "code", "libelle", "stock_hl", "fichier", "ligne"]
        ),
        on="code",
        validate="one_to_many",
    )
    assert len(obs) == 4 * len(ref) and not obs.duplicated(["code", "annee"]).any()
    save(obs, "stock_codes")
    x = (
        obs.groupby(["produit", "famille", "annee"])
        .stock_hl.agg(
            n="size", publics="count", stock_hl=lambda t: t.sum(min_count=len(t))
        )
        .reset_index()
    )
    x["avant"] = x.groupby("produit").stock_hl.shift()
    x["variation_pct"] = 100 * (x.stock_hl / x.avant - 1)
    save(x, "fiches")


def economie():
    a = pd.read_csv(C / "vrac_source.csv")
    a["evolution_pct"] = 100 * (a.c2026 / a.c2025 - 1)
    a["dernier"] = a.rang == a.groupby(["serie", "couleur"]).rang.transform("max")
    save(a, "vrac")
    v = a[(a.dernier) & (a.serie == "Contrats IGP")].set_index("couleur")
    p = a[(a.dernier) & (a.serie == "Prix IGP")].set_index("couleur")
    oc = a[(a.dernier) & (a.serie == "Dont IGP Oc")].set_index("couleur")
    cols = ["c2024", "c2025", "c2026"]
    assert (oc[cols] <= v[cols]).all().all()
    z = pd.DataFrame(
        dict(
            contrats_pct=v.evolution_pct,
            prix_nov_pct=p.evolution_pct,
            part_oc_pct=100 * oc.c2026 / v.c2026,
            hors_oc_pct=100 * ((v.c2026 - oc.c2026) / (v.c2025 - oc.c2025) - 1),
        )
    ).reset_index()
    z.loc[len(z)] = [
        "Ensemble",
        100 * (v.c2026.sum() / v.c2025.sum() - 1),
        np.nan,
        100 * oc.c2026.sum() / v.c2026.sum(),
        100 * ((v.c2026.sum() - oc.c2026.sum()) / (v.c2025.sum() - oc.c2025.sum()) - 1),
    ]
    save(z, "point_marche")
    prod = (
        pd.read_csv(DATA / "production.csv")
        .groupby(["annee", "code_dept"])
        .production_hl.sum()
    )
    est = (
        pd.read_csv(C / "recolte_novembre.csv").set_index("code_dept").estimation_mhl
        * 1e6
    )
    rows = []
    for y in range(2023, 2026):
        w = load_workbook(
            ROOT / "data/raw" / f"production_{y}.xlsx", read_only=True, data_only=True
        )
        for i, r in enumerate(
            w.worksheets[0].iter_rows(max_col=21, values_only=True), 1
        ):
            if str(r[0])[:2] not in ["11", "34", "30", "66"]:
                continue
            dep = int(r[0][:2])
            rows.append(
                [y, dep, r[20], prod[y, dep], prod[y, dep] / r[20], est[dep], i]
            )
        w.close()
    q = pd.DataFrame(
        rows,
        columns="annee code_dept toutes_hl ig_hl part estimation_2026_hl ligne".split(),
    )
    assert q.part.between(0, 1).all() and len(q) == 12
    save(q, "parts_recolte")
    q = q[q.code_dept.isin([11, 34])]
    annual = q.groupby("annee").ig_hl.sum()
    # Répliquer les parts départementales de chaque année, sans combiner deux extrêmes.
    proxy = (q.part * q.estimation_2026_hl).groupby(q.annee).sum()
    b = pd.read_csv(DATA / "bilan_11_34.csv")
    b.index = b.campagne.str[:4].astype(int)
    hist = b.loc[2023:2025, ["sorties_hl", "stock_hl"]].copy()
    hist["debut_hl"] = b.stock_hl.shift(1)
    hist["production_hl"] = annual
    hist["residuel_hl"] = hist.stock_hl - hist.debut_hl - annual + hist.sorties_hl
    hist["proxy_2026_hl"] = proxy
    save(hist.reset_index(), "pont")
    s0 = b.stock_hl.iloc[-1]
    q0 = b.sorties_hl.iloc[-1]
    ecarts = hist.residuel_hl
    # Tests de tension fondés sur des variations de campagne réellement observées.
    variations = b.sorties_hl.pct_change().dropna()
    scenarios = []
    for cas, variation in [
        ("Débouchés en recul", variations.quantile(0.10)),
        ("Rythme inchangé", 0.0),
        ("Reprise des sorties", variations.quantile(0.90)),
    ]:
        for hypo, p0 in [
            ("Bas", proxy.min()),
            ("Médian", proxy.median()),
            ("Haut", proxy.max()),
        ]:
            for res, r in [
                ("Min", ecarts.min()),
                ("Médian", ecarts.median()),
                ("Max", ecarts.max()),
                ("Zéro", 0.0),
            ]:
                volume = q0 * (1 + variation)
                solde = s0 + p0 + r - volume
                scenarios.append(
                    [
                        cas,
                        hypo,
                        res,
                        s0,
                        p0,
                        r,
                        variation * 100,
                        volume,
                        solde,
                        solde - s0,
                        12 * solde / volume,
                        p0 + r,
                    ]
                )
    grille = pd.DataFrame(
        scenarios,
        columns="scenario offre ajustement debut_hl production_hl residuel_hl variation_pct sorties_hl solde_hl ecart_hl mois seuil_hl".split(),
    )
    save(grille, "grille")
    save(
        grille[(grille.offre == "Médian") & (grille.ajustement == "Médian")],
        "prospective",
    )
    # Les 4 départements forment un comparateur administratif constant.
    flux = pd.read_csv(DATA / "flux_ig.csv")
    region = flux.groupby("campagne").ig_mois_hl.sum().to_frame("quatre_hl")
    region["deux_hl"] = b.sorties_hl.values
    region[["quatre_pct", "deux_pct"]] = 100 * region.pct_change()
    save(region.reset_index(), "territoires")
    seg = (
        pd.read_csv(DATA / "ventilation.csv")
        .query("code_dept in (11,34)")
        .groupby(["campagne", "categorie"])
        .analyse_hl.sum()
        .reset_index()
    )
    seg["evolution_pct"] = 100 * seg.groupby("categorie").analyse_hl.pct_change()
    save(seg, "segments")


if __name__ == "__main__":
    produits()
    economie()
