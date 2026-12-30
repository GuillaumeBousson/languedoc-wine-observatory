"""Contrôles des observations, des calculs et des fichiers remis au lecteur."""

import json
import sqlite3
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def read(name, folder="outputs"):
    if name in {
        "scores",
        "trajectoires",
        "validation",
        "projection",
        "projection_mensuelle",
    }:
        folder = "outputs/complements"
    return pd.read_csv(ROOT / folder / (name + ".csv"))


class TestObservatoire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(
            (ROOT / "data/observatoire.sqlite").as_uri() + "?mode=ro", uri=True
        )
        cls.v = read("validation")
        cls.s = read("scores")
        cls.b = read("bilan_11_34", "data/processed")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_dates(self):
        dates = pd.date_range("2016-08-01", periods=120, freq="MS")
        f = read("flux_ig", "data/processed")
        self.assertEqual(len(f), 480)
        for _, g in f.groupby("code_dept"):
            self.assertListEqual(sorted(g.date), list(dates.strftime("%Y-%m-%d")))

    def test_ventilation(self):
        cols = ["date", "code_dept"]
        f = read("flux_ig", "data/processed").set_index(cols).sort_index()
        detail = read("ventilation", "data/processed")
        self.assertEqual(len(detail), 960)
        pd.testing.assert_series_equal(
            f.ig_mois_hl, detail.groupby(cols).analyse_hl.sum(), check_names=False
        )
        self.assertEqual(int(detail.reconstitue.sum()), 4)

    def test_chaine_des_cumuls(self):
        c = read("controle_161a", "data/processed")
        cols = ["campagne", "code_dept"]
        pd.testing.assert_series_equal(
            c[c.rang_mois == 12].set_index(cols).cumul_ig.sort_index(),
            c.groupby(cols).ig_mois_hl.sum(),
            check_names=False,
        )
        self.assertTrue(c.ecart_chaine_hl.eq(0).all())

    def test_controle_mars_2024(self):
        a = read("alertes", "data/processed")
        self.assertEqual(len(a), 8)
        f = read("contributions").query("campagne=='2023-2024'")
        self.assertEqual(f.volume_hl.sum() - f.publie_hl.sum(), 678916)

    def test_bilan_sql(self):
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        t = pd.read_sql_query(
            "SELECT campagne,SUM(volume_hl) volume FROM mensuel GROUP BY campagne ORDER BY campagne",
            self.db,
        )
        np.testing.assert_array_equal(t.volume, self.b.sorties_hl)
        self.assertEqual(t.volume.iloc[-1], 7488948)
        self.assertAlmostEqual(self.b.stock_hl.iloc[-1], 3195061.87, places=2)
        self.assertAlmostEqual(self.b.mois_equivalents.iloc[-1], 5.1196, places=4)

    def test_contributions(self):
        c = read("contributions").query("campagne=='2025-2026'")
        self.assertEqual(c.ecart_hl.sum(), -155599)
        self.assertEqual(c.query("departement=='Aude'").ecart_hl.sum(), -186674)
        self.assertAlmostEqual(
            c.contribution_points.sum(),
            100 * (self.b.sorties_hl.iloc[-1] / self.b.sorties_hl.iloc[-2] - 1),
            places=5,
        )

    def test_separation_temporelle(self):
        m = read("trajectoires")
        self.assertTrue((m.mois > m.origine).all())
        mois = pd.to_datetime(m.mois).dt.to_period("M").astype("int64")
        origine = pd.to_datetime(m.origine).dt.to_period("M").astype("int64")
        self.assertTrue((mois - origine == m.pas).all())
        self.assertEqual(len(self.v), 728)
        self.assertTrue((self.v.fin <= "2026-07-31").all())
        self.assertEqual(self.v.modele.nunique(), 7)
        for h, n in [(6, 55), (12, 49)]:
            v = self.v[self.v.horizon == h]
            self.assertTrue(v.groupby("modele").size().eq(n).all())
            columns = ["origine", "modele"]
            summed = m[m.pas <= h].groupby(columns)[["prevu_hl", "observe_hl"]].sum()
            v = v.set_index(columns)
            np.testing.assert_allclose(
                summed.loc[v.index], v[["prevu_hl", "observe_hl"]], atol=0.01
            )

    def test_bornes_sans_fuite(self):
        for _, g in self.v.groupby(["modele", "horizon"]):
            for r in g.itertuples():
                e = g.loc[g.fin <= r.origine, "erreur_hl"]
                self.assertEqual(len(e), r.n_calibration)
                if len(e) >= 20:
                    self.assertAlmostEqual(
                        r.borne_basse, r.prevu_hl - e.quantile(0.9), places=3
                    )
                    self.assertAlmostEqual(
                        r.borne_haute, r.prevu_hl - e.quantile(0.1), places=3
                    )
                    self.assertEqual(
                        r.couvert, float(r.borne_basse <= r.observe_hl <= r.borne_haute)
                    )
                else:
                    self.assertTrue(pd.isna(r.couvert))

    def test_scores(self):
        s = self.s.query("periode=='ensemble'")
        for u in s.itertuples():
            g = self.v[(self.v.modele == u.modele) & (self.v.horizon == u.horizon)]
            self.assertAlmostEqual(
                u.wape_pct, 100 * g.erreur_hl.abs().sum() / g.observe_hl.sum(), places=5
            )
        self.assertTrue(self.s[self.s.periode == "jusque_juillet_2024"].n.eq(37).all())
        self.assertTrue(self.s[self.s.periode == "juillet_complet"].n.eq(5).all())
        self.assertEqual(
            s.loc[s.groupby("horizon").mae_hl.idxmin(), "modele"].tolist(),
            ["Lissage additif"] * 2,
        )

    def test_projection(self):
        p = read("projection")
        m = read("projection_mensuelle")
        self.assertTrue(m.observe_hl.isna().all())
        self.assertEqual(m.mois.min(), "2026-08-01")
        self.assertEqual(m.mois.max(), "2027-07-01")
        for r in p.itertuples():
            f = m[(m.modele == r.modele) & (m.pas <= r.horizon)]
            self.assertAlmostEqual(f.prevu_hl.sum(), r.prevu_hl, places=3)

    def test_scenarios(self):
        f = read("scenarios")
        self.assertEqual(len(f), 124)
        np.testing.assert_allclose(
            f.total_hl, 7488948 + f.segment_hl * f.choc_pct / 100
        )

    def test_livrables(self):
        self.assertEqual(len(list((ROOT / "powerbi").rglob("page.json"))), 10)
        model = json.loads(
            (ROOT / "powerbi/Vignes.SemanticModel/model.bim").read_bytes()
        )
        self.assertEqual(len(model["model"]["tables"]), 17)
        html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertIn("Lissage robuste", html)
        for marker in ["/*DONNEES*/", "/*NAVIGATION*/", "/*VUES*/", "/*CALENDRIER*/"]:
            self.assertNotIn(marker, html)
        for name in ["note-economique", "etude-viticole", "methodes-prevision"]:
            self.assertTrue(
                (ROOT / "reports" / (name + ".pdf")).read_bytes().startswith(b"%PDF")
            )
