"""Stocks à la production au 31 juillet. Deux grains distincts, jamais additionnés."""

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1] / "data"
OUT = ROOT / "processed"
CODES = {"1B515": "Blanc", "1S515": "Rosé", "1R515": "Rouge"}


def main():
    depots, produits = [], []
    for year in range(2023, 2027):
        jour = f"{year}-07-31"
        wb = load_workbook(
            ROOT / "raw" / f"stocks_{year}.xlsx", read_only=True, data_only=True
        )
        s = wb.worksheets[0]
        assert "production" in s.title.lower()
        for i, row in enumerate(s.iter_rows(max_col=19, values_only=True), 1):
            if i == 12:
                assert (
                    list(row[3:12])
                    == ["AOP"] * 3 + ["IGP avec cépage"] * 3 + ["IGP sans cépage"] * 3
                )
            if i == 13:
                assert list(row[3:12]) == ["Blanc", "Rosé", "Rouge"] * 3
            if str(row[0]) not in ("11", "30", "34", "66"):
                continue
            for j, couleur in enumerate(["Blanc", "Rosé", "Rouge"]):
                a, avec, sans = row[3 + j], row[6 + j], row[9 + j]
                assert all(
                    isinstance(v, (int, float)) and v >= 0 for v in (a, avec, sans)
                )
                for cat, val in [("AOP", a), ("IGP", avec + sans)]:
                    depots.append(
                        (jour, str(row[0]), row[1], cat, couleur, round(val, 2), i)
                    )
        wb.close()
        wb = load_workbook(
            ROOT / "raw" / f"produits_{year}.xlsx", read_only=True, data_only=True
        )
        for i, row in enumerate(wb.worksheets[0].values, 1):
            code = str(row[1]).strip()
            if code not in CODES:
                continue
            assert (
                row[0] == "AOP"
                and "Faugères" in row[2]
                and isinstance(row[3], (int, float))
            )
            produits.append((jour, code, row[2], CODES[code], round(row[3], 2), i))
        wb.close()
    stock = pd.DataFrame(
        depots,
        columns=[
            "date_stock",
            "code_dept",
            "departement",
            "categorie",
            "couleur",
            "stock_hl",
            "ligne",
        ],
    )
    produit = pd.DataFrame(
        produits,
        columns=[
            "date_stock",
            "code_produit",
            "libelle",
            "couleur",
            "stock_hl",
            "ligne",
        ],
    )
    assert (
        len(stock) == 96
        and not stock.duplicated(
            ["date_stock", "code_dept", "categorie", "couleur"]
        ).any()
    )
    assert (
        len(produit) == 12
        and not produit.duplicated(["date_stock", "code_produit"]).any()
    )
    stock.to_csv(OUT / "stocks_production.csv", index=False)
    produit.to_csv(OUT / "faugeres.csv", index=False)
    f = pd.read_csv(OUT / "flux_ig.csv")
    f = (
        f[f.perimetre == "Principal"]
        .groupby("campagne")
        .ig_mois_hl.sum()
        .to_frame("sorties_hl")
    )
    st = stock[stock.code_dept.isin(["11", "34"])].groupby("date_stock").stock_hl.sum()
    st.index = [f"{int(d[:4]) - 1}-{d[:4]}" for d in st.index]
    f = f.join(st)
    f["mois_equivalents"] = 12 * f.stock_hl / f.sorties_hl
    f["variation_sorties_pct"] = 100 * f.sorties_hl.pct_change()
    f["variation_stock_pct"] = 100 * f.stock_hl.pct_change(fill_method=None)
    print(f.round(2))
    print(produit)
    f.to_csv(OUT / "bilan_11_34.csv", float_format="%.4f")


if __name__ == "__main__":
    main()
