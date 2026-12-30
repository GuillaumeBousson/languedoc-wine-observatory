"""Lecture descriptive des déclarations de production. Les colonnes de couleur excluent K."""

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1] / "data"
result = []
for year in [2023, 2024, 2025]:
    wb = load_workbook(
        ROOT / "raw" / f"production_{year}.xlsx", read_only=True, data_only=True
    )
    for line, r in enumerate(
        wb.worksheets[0].iter_rows(max_col=21, values_only=True), 1
    ):
        dep = str(r[0]).strip()[:2]
        if dep not in ("11", "34", "30", "66"):
            continue
        for cat, j in [("AOP", 7), ("IGP", 11)]:
            for k, c in enumerate(["Blanc", "Rouge", "Rosé"]):
                v = r[j + k]
                assert isinstance(v, (int, float)) and v >= 0
                result.append([year, dep, cat, c, round(v, 2), line])
    wb.close()
p = pd.DataFrame(
    result,
    columns=["annee", "code_dept", "categorie", "couleur", "production_hl", "ligne"],
)
assert (
    len(p) == 72
    and not p.duplicated(["annee", "code_dept", "categorie", "couleur"]).any()
)
p.to_csv(ROOT / "processed" / "production.csv", index=False)
g = p[p.code_dept.isin(["11", "34"])].groupby("annee").production_hl.sum()
print(g, g.pct_change())
