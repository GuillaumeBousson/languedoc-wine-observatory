"""Extraction reproductible des états 161 A (DGDDI), août 2016 à juillet 2026."""

import unicodedata
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd
import xlrd

ROOT = Path(__file__).resolve().parents[1] / "data"
RAW = ROOT / "raw"
OUT = ROOT / "processed"
DEPS = {"11": "Aude", "30": "Gard", "34": "Hérault", "66": "Pyrénées-Orientales"}
MONTHS = [
    "aou",
    "sep",
    "oct",
    "nov",
    "dec",
    "jan",
    "fev",
    "mar",
    "avr",
    "mai",
    "juin",
    "juil",
]


def norm(s):
    return (
        unicodedata.normalize("NFKD", str(s))
        .encode("ascii", "ignore")
        .decode()
        .lower()
        .strip()
    )


def sheets(path):
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.startswith(("aout", "1")):
                    s = xlrd.open_workbook(
                        file_contents=archive.read(name)
                    ).sheet_by_index(0)
                    yield name, [s.row_values(i) for i in range(s.nrows)]
    elif path.suffix == ".xls":
        for s in xlrd.open_workbook(str(path)).sheets():
            if "161a" in norm(s.name).replace(" ", ""):
                yield s.name, [s.row_values(i) for i in range(s.nrows)]
    else:
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        for ws in wb:
            if "161a" in norm(ws.title).replace(" ", ""):
                yield (
                    ws.title,
                    list(ws.iter_rows(max_row=130, max_col=12, values_only=True)),
                )
        wb.close()


def extract(year):
    file = (
        RAW / f"{year}.{('zip' if year == 2016 else 'xls' if year < 2022 else 'xlsx')}"
    )
    for title, rows in sheets(file):
        # Titres des onglets parfois abrégés, voire absents dans les archives anciennes.
        h = norm(" ".join(str(c) for r in rows[:32] for c in r))
        month = [i for i, m in enumerate(MONTHS) if m in norm(title)]
        assert len(month) == 1 and "chais" in h and "aop" in h and "igp" in h, (
            year,
            title,
            h,
        )
        assert any(norm(r[1]) == "aop" and norm(r[2]) == "igp" for r in rows[:32])
        k = month[0]
        # Le libellé interne de juin 2018 indique mai. Les deux raccords
        # de cumuls et l’onglet concordent pour juin.
        assert (MONTHS[k] not in h) == (year == 2017 and k == 10)
        date = pd.Timestamp(year, 8, 1) + pd.DateOffset(months=k)
        # Jusqu'en 2021, l'onglet d'août regroupe les tableaux A et B.
        joint = k == 0 and year < 2022
        for line, r in enumerate(rows, 1):
            dep = str(r[0]).strip()[:2]
            if dep not in DEPS or len(str(r[0])) > 35:
                continue
            assert norm(DEPS[dep])[:4] in norm(r[0]), (year, title, line, r[0])
            a, b, c = r[1], r[2], r[3 if joint else 5]
            total = r[4 if joint else 8]
            prev = 0 if joint else r[3]
            cumulative = a + b if joint else r[4]
            yield (
                date.strftime("%Y-%m-%d"),
                f"{year}-{year + 1}",
                k + 1,
                dep,
                DEPS[dep],
                a,
                b,
                c,
                total,
                prev,
                cumulative,
                file.name,
                title,
                line,
            )


def build():
    df = pd.DataFrame(
        [row for year in range(2016, 2026) for row in extract(year)],
        columns=[
            "date",
            "campagne",
            "rang_mois",
            "code_dept",
            "departement",
            "aop",
            "igp",
            "sans_ig",
            "total_mois",
            "ig_anterieur",
            "cumul_ig",
            "fichier",
            "feuille_ou_membre",
            "ligne",
        ],
    )
    df = df.sort_values(["code_dept", "date"]).reset_index(drop=True)
    for c in ["aop", "igp", "sans_ig", "total_mois", "ig_anterieur", "cumul_ig"]:
        vals = pd.to_numeric(df[c])
        assert (vals.notna() & (vals % 1 == 0)).all(), df[vals.isna() | (vals % 1 != 0)]
        df[c] = vals.astype(int)
    assert len(df) == 480 and not df.duplicated(["date", "code_dept"]).any()
    assert df[["aop", "igp"]].ge(0).all().all()
    df["ecart_total_hl"] = df.aop + df.igp + df.sans_ig - df.total_mois
    df["ecart_ig_hl"] = df.aop + df.igp + df.ig_anterieur - df.cumul_ig
    df["ecart_chaine_hl"] = (
        df.groupby(["campagne", "code_dept"]).cumul_ig.shift(fill_value=0)
        - df.ig_anterieur
    )
    flags = ["ecart_total_hl", "ecart_ig_hl", "ecart_chaine_hl"]
    print(df[flags].ne(0).sum())
    # Le cumul IG moins les antérieurs donne le flux IG du mois.
    # En août sur feuille partagée, le premier flux est la somme AOP + IGP.
    df["ig_mois_hl"] = df.cumul_ig - df.ig_anterieur
    df["ecart_hors_ig_hl"] = df.total_mois - df.sans_ig - df.ig_mois_hl
    assert (df.ecart_chaine_hl == 0).all()
    assert df.ig_mois_hl.gt(0).all()
    mars = df.ecart_ig_hl.ne(0)
    mai = df.ecart_hors_ig_hl.ne(0)
    assert (mars == df.date.eq("2024-03-01")).all()
    assert (mai == df.date.eq("2025-05-01")).all()
    assert df.loc[mars, "ecart_hors_ig_hl"].eq(0).all()
    df["statut"] = "coherent"
    df.loc[mars, "statut"] = "ventilation_ig_incertaine"
    df.loc[mai, "statut"] = "ecart_hors_ig"
    df["igp_implicite_hl"] = df.ig_mois_hl - df.aop
    assert df.igp_implicite_hl.gt(0).all()
    df["alerte_entete"] = df.date.eq("2018-06-01")
    df.to_csv(OUT / "controle_161a.csv", index=False)
    df.loc[mars | mai].to_csv(OUT / "alertes.csv", index=False)
    dims = ["date", "campagne", "rang_mois", "code_dept", "departement", "statut"]
    dep = df[dims + ["ig_mois_hl"]].copy()
    dep["perimetre"] = dep.code_dept.map(
        lambda c: "Principal" if c in ("11", "34") else "Comparaison"
    )
    dep.to_csv(OUT / "flux_ig.csv", index=False)
    # La ventilation alternative suppose que l'AOP publiée est exacte.
    # Ne jamais ajouter le flux IG agrégé aux deux lignes AOP et IGP.
    tidy = df.melt(
        id_vars=dims + ["igp_implicite_hl"],
        value_vars=["aop", "igp"],
        var_name="categorie",
        value_name="publie_hl",
    )
    tidy.categorie = tidy.categorie.str.upper()
    tidy["analyse_hl"] = tidy.publie_hl.where(
        tidy.categorie == "AOP", tidy.igp_implicite_hl
    )
    tidy.drop(columns="igp_implicite_hl", inplace=True)
    tidy["reconstitue"] = tidy.analyse_hl.ne(tidy.publie_hl)
    assert tidy.reconstitue.sum() == 4 and len(tidy) == 960
    tidy.sort_values(["date", "code_dept", "categorie"]).to_csv(
        OUT / "ventilation.csv", index=False
    )
    print("Contrôles terminés. Source DGDDI, états 161 A.")


if __name__ == "__main__":
    build()
