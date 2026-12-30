"""Contrôles des projections, de leur calendrier et des nouveaux indicateurs."""

import sqlite3
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def read(n):
    return pd.read_csv(ROOT / "outputs" / (n + ".csv"))


class TestPrevisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = read("previsions_cumulees")
        cls.v = cls.c.dropna(subset=["observe_hl"])
        cls.m = read("previsions_mensuelles")
        cls.ets = cls.v.query(
            "serie=='Total' and modele=='Lissage additif' and horizon==12"
        ).sort_values("origine")

    def test_origines(self):
        self.assertEqual(len(self.v), 2600)
        self.assertEqual(self.c.observe_hl.isna().sum(), 50)
        for h, n in [(6, 55), (12, 49)]:
            v = self.v.loc[self.v.horizon == h]
            self.assertTrue(v.groupby(["serie", "modele"]).size().eq(n).all())
            self.assertEqual(v.fin.max(), "2026-07-31")
            self.assertTrue(v.origine.str.endswith("07-31").sum() == 125)
        self.assertEqual(
            set(self.c.loc[self.c.observe_hl.isna(), "origine"]), {"2026-07-31"}
        )

    def test_calendrier_et_cumuls(self):
        k = ["serie", "modele", "origine"]
        m = self.m
        t = lambda x: pd.to_datetime(x).dt.to_period("M").astype("int64")
        np.testing.assert_array_equal(t(m.fin) - t(m.origine), m.pas)
        for h in (6, 12):
            c = self.c[self.c.horizon == h].set_index(k)
            cols = ["prevu_hl", "observe_hl"]
            s = m[m.pas <= h].groupby(k)[cols].sum(min_count=h)
            np.testing.assert_allclose(s.loc[c.index], c[cols], atol=1e-4, rtol=0)

    def test_reconciliation(self):
        for df, i in [(self.c, "horizon"), (self.m, "pas")]:
            a = (
                df.query("modele=='Lissage additif' and serie!='Total'")
                .groupby(["origine", i])
                .prevu_hl.sum()
            )
            q = df.query("modele=='Somme des lissages'").set_index(["origine", i])
            np.testing.assert_allclose(a.loc[q.index], q.prevu_hl, atol=1e-4, rtol=0)

    def test_calibration(self):
        for df, i in [(self.c, "horizon"), (self.m, "pas")]:
            for _, g in df.groupby(["serie", "modele", i]):
                g = g.sort_values("origine")
                arr = g.erreur_hl.values
                count = (g.fin.values[:, None] <= g.origine.values).sum(axis=0)
                np.testing.assert_array_equal(count, g.n_cal)
                self.assertTrue(
                    g.loc[g.n_cal < 20, ["bas", "haut", "couvert"]].isna().all().all()
                )
                for z in g[g.n_cal >= 20].itertuples():
                    low, high = z.prevu_hl - np.quantile(arr[: z.n_cal], [0.90, 0.10])
                    self.assertAlmostEqual(low, z.bas, places=4)
                    self.assertAlmostEqual(high, z.haut, places=4)

    def test_surestimations(self):
        self.assertTrue(self.ets.erreur_hl.tail(24).gt(0).all())
        self.assertLess(self.ets.erreur_hl.iloc[-25], 0)
        self.assertEqual(self.ets.couvert.count(), 18)
        self.assertEqual(self.ets.couvert.sum(), 13)

    def test_scores_et_origines(self):
        s = read("performance")
        for r in s[s.groupe.isin(["Juillet", "Ensemble"])].itertuples():
            v = self.v
            e = v[
                (v.serie == r.serie) & (v.horizon == r.horizon) & (v.modele == r.modele)
            ]
            if r.groupe == "Juillet":
                e = e[e.origine.str.endswith("07-31")]
            self.assertAlmostEqual(
                100 * e.erreur_hl.abs().sum() / e.observe_hl.sum(), r.wape, places=5
            )
            self.assertEqual(r.n, len(e))

    def test_biais_en_temps_reel(self):
        m = read("biais_historique")
        for r in m.query("serie=='Total' and horizon==12").itertuples():
            past = self.ets.loc[self.ets.fin <= r.origine, "erreur_hl"]
            self.assertEqual(len(past), r.n_cal)
            self.assertGreaterEqual(r.n_cal, 12)
            self.assertAlmostEqual(r.brut - past.mean(), r.moyenne, places=4)
            self.assertAlmostEqual(r.brut - past.median(), r.mediane, places=4)
            self.assertAlmostEqual(r.brut - past.tail(12).mean(), r.mobile12, places=4)

    def test_gain_blocs(self):
        s = read("blocs_distincts")
        a = read("comparaison")
        for k, g in s.groupby(["serie", "modele", "horizon"]):
            serie, modele, h = k
            self.assertEqual(set(range(h)), set(g.decalage))
            self.assertEqual(g.n.sum(), 49 if h == 12 else 55)
            if modele != "Naïf saisonnier":
                b = a[(a.serie == serie) & (a.modele == modele) & (a.horizon == h)]
                self.assertEqual(len(b), 3)
                np.testing.assert_allclose(
                    b.gain_hl, np.average(g.gain_moyen_hl, weights=g.n), atol=0.01
                )

    def test_juin_juillet(self):
        t = read("mensuel").set_index("date").volume_hl
        u = read("choc_2020").query("serie=='Total'")
        for r in u.itertuples():
            self.assertEqual(t.loc[r.date], r.brut_hl)
            self.assertAlmostEqual(
                t.loc[[str(i) + r.date[4:] for i in [2017, 2018, 2019]]].mean(),
                r.moyenne3_hl,
                places=4,
            )
        self.assertEqual(u.surplus_hl.sum(), 825940)

    def test_mutations_de_stock(self):
        g = read("grille")
        self.assertEqual(
            len(g.drop_duplicates(["scenario", "offre", "ajustement"])), 36
        )
        np.testing.assert_allclose(
            g.solde_hl,
            g.debut_hl + g.production_hl + g.residuel_hl - g.sorties_hl,
            atol=0.01,
        )
        np.testing.assert_allclose(g.ecart_hl, g.solde_hl - g.debut_hl, atol=0.01)
        q = g.query("variation_pct==0 and offre=='Médian'")
        self.assertLess(q.ecart_hl.min(), 0)
        self.assertGreater(q.ecart_hl.max(), 0)

    def test_masquage(self):
        g = read("fiches")
        self.assertEqual(len(g), 20)
        self.assertEqual(len(read("stock_codes")), 44)
        self.assertTrue(
            g.loc[g.n > g.publics, ["stock_hl", "variation_pct"]].isna().all().all()
        )
        with sqlite3.connect(
            (ROOT / "data/observatoire.sqlite").as_uri() + "?mode=ro", uri=True
        ) as db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM alertes_produits").fetchone()[0], 3
            )
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM selection_juillet WHERE n=5"
                ).fetchone()[0],
                50,
            )

    def test_contrats(self):
        v = read("vrac").query("serie=='Contrats IGP' and rang==17")
        self.assertEqual(len(v), 3)
        f = read("point_marche").set_index("couleur")
        self.assertAlmostEqual(
            100 * (v.c2026.sum() / v.c2025.sum() - 1),
            f.loc["Ensemble", "contrats_pct"],
            places=4,
        )
        self.assertLess(f.loc["Rouge", "contrats_pct"], 0)
        self.assertGreater(f.loc["Rosé", "contrats_pct"], 0)

    def test_referentiel(self):
        r = read("referentiel")
        self.assertTrue(r.produit.is_unique)
        self.assertEqual(len(r.query("interprofession=='CIVL'")), 35)
        self.assertEqual(
            r.loc[r.produit == "Pays d’Oc", "interprofession"].item(), "Inter Oc"
        )
        sel = r.dropna(subset=["codes_suivis"])
        self.assertEqual(set(sel.produit), set(read("fiches").produit))
        self.assertEqual(
            set(sel.codes_suivis.str.split(" / ").explode()),
            set(read("stock_codes").code),
        )
