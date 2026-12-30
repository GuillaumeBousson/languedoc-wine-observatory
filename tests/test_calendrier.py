"""Contrôles du changement de calendrier et de la disponibilité des observations."""

import sqlite3
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return pd.read_csv(ROOT / "outputs" / (name + ".csv"))


class Calendrier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = read("trajectoires_longues")
        cls.annual = read("perspectives_annuelles")
        cls.scores = read("scores_calendrier")

    def test_information_par_date(self):
        p = self.paths
        self.assertEqual(len(p), 25 * 56 * 17)
        key = ["serie", "modele", "origine", "pas"]
        self.assertFalse(p.duplicated(key).any())
        self.assertTrue(p.pas.between(1, 17).all())
        self.assertTrue(p.observe_hl.isna().eq(p.fin > "2026-07-31").all())
        self.assertTrue(p.prevu_hl.gt(0).all())
        months = pd.to_datetime(p.fin).dt.to_period("M").astype(int)
        origins = pd.to_datetime(p.origine).dt.to_period("M").astype(int)
        np.testing.assert_array_equal(months - origins, p.pas)
        ref = read("previsions_mensuelles")
        common = ref.merge(p, on=key, validate="1:1")
        self.assertEqual(len(common), len(ref))
        np.testing.assert_allclose(
            common.prevu_hl_x, common.prevu_hl_y, rtol=0, atol=0.00001
        )

    def test_pas_recursifs_du_naif(self):
        # L'année précédente n'est plus observable aux pas 13 à 17.
        raw = read("mensuel")
        index = raw.set_index(pd.to_datetime(raw.date).dt.to_period("M")).volume_hl
        x = self.paths.query("serie=='Total' and modele=='Naïf saisonnier'")
        for row in x.itertuples():
            observed = pd.Period(row.fin, freq="M") - (24 if row.pas > 12 else 12)
            self.assertLessEqual(observed, pd.Period(row.origine, freq="M"))
            self.assertEqual(index.loc[observed], row.prevu_hl)

    def test_annees_et_statuts(self):
        x = read("mois_civils")
        self.assertEqual(len(x), 300)
        self.assertTrue(x.observe_2026_hl.notna().eq(x.mois <= 7).all())
        self.assertTrue(x.estime_2026_hl.notna().eq(x.mois > 7).all())
        self.assertTrue(x.prevu_2027_hl.notna().all())
        for _, g in x.groupby(["serie", "modele"]):
            self.assertEqual(sorted(g.mois), list(range(1, 13)))
        self.assertEqual(
            int(
                x.query(
                    "serie=='Total' and modele=='Lissage additif'"
                ).observe_2026_hl.sum()
            ),
            4923116,
        )

    def test_raccord_sql(self):
        cn = sqlite3.connect(
            (ROOT / "data/observatoire.sqlite").as_uri() + "?mode=ro", uri=True
        )
        try:
            d = pd.read_sql_query("select * from controle_calendrier", cn).merge(
                self.annual, on=["serie", "modele"], validate="1:1"
            )
        finally:
            cn.close()
        self.assertEqual(len(d), 25)
        for k in ["annee_2027_hl", "annee_2026_estimee_hl", "campagne_hl"]:
            np.testing.assert_allclose(d[k + "_x"], d[k + "_y"], rtol=0, atol=0.001)
        np.testing.assert_allclose(
            d.decalage_hl, d.annee_2027_hl_x - d.campagne_hl_x, atol=0.001
        )
        a = d.query("modele in ['Lissage additif','Naïf saisonnier']")
        np.testing.assert_allclose(a.decalage_hl, 0, atol=0.001)
        self.assertTrue(
            d.query("serie=='Total' and modele=='SARIMA'")
            .decalage_hl.abs()
            .gt(40000)
            .all()
        )

    def test_annees_non_evaluables(self):
        z = read("historique_juillet").query("periode=='Année civile'")
        self.assertTrue(z.loc[z.fin >= "2026-01", "observe_hl"].isna().all())
        self.assertTrue(z.loc[z.fin.str.startswith("2026"), "n_obs"].eq(7).all())
        y = read("mensuel")
        cal = y.groupby(y.date.str[:4]).volume_hl.sum()
        v = z[z.observe_hl.notna()]
        totals = v[v.serie == "Total"]
        np.testing.assert_array_equal(totals.observe_hl, totals.fin.str[:4].map(cal))
        split = v[v.modele == "Lissage additif"].pivot(
            index="fin", columns="serie", values="observe_hl"
        )
        np.testing.assert_array_equal(split.AOP + split.IGP, split.Total)
        self.assertEqual(set(v.fin.str[:4]), {"2022", "2023", "2024", "2025"})

    def test_pertes_et_calibration(self):
        c = read("cumuls_calendrier")
        for period, n, sample in [
            ("Année civile", 44, 4),
            ("Campagne", 49, 5),
            ("Août à décembre N", 55, 5),
        ]:
            s = self.scores[self.scores.periode == period]
            self.assertTrue(s.query("groupe=='Juillet'").n.eq(sample).all())
            self.assertTrue(s.query("groupe=='Toutes dates'").n.eq(n).all())
        sub = c[(c.periode == "Année civile") & c.observe_hl.notna()]
        for (serie, model), g in sub.groupby(["serie", "modele"]):
            z = self.scores[
                (self.scores.periode == "Année civile")
                & (self.scores.serie == serie)
                & (self.scores.modele == model)
            ]
            t = z[z.groupe == "Toutes dates"].iloc[0]
            m = g[g.origine.str.endswith("07-31")]
            self.assertAlmostEqual(
                m.erreur_hl.abs().mean(),
                z[z.groupe == "Juillet"].mae_hl.iloc[0],
                places=4,
            )
            self.assertAlmostEqual(
                t.prevu_hl - g.erreur_hl.quantile(0.9), t.bas_hl, places=4
            )
            self.assertAlmostEqual(
                t.prevu_hl - g.erreur_hl.quantile(0.1), t.haut_hl, places=4
            )
            self.assertEqual(t.n_bandes, 8)
            e = g.erreur_hl.to_numpy()
            k = np.array([(g.fin <= o).sum() for o in g.origine])
            count = sum(
                np.quantile(e[:j], 0.1) <= r <= np.quantile(e[:j], 0.9)
                for j, r in zip(k, e)
                if j >= 20
            )
            self.assertEqual(t.couverts, count)

    def test_transposition(self):
        z = read("test_conjoncture")
        np.testing.assert_allclose(
            z.transfert_hl,
            z.reconduction_hl * (1 + z.taux_pct / 100),
            atol=0.005,
            rtol=0,
        )
        self.assertTrue(z.annee.eq(2026).eq(z.observe_hl.isna()).all())
        self.assertEqual(
            z.groupby("serie").observe_hl.count().to_dict(), {"Total": 3, "IGP": 1}
        )
        t = z[z.serie == "Total"]
        self.assertEqual(round(t.erreur_transfert_hl.abs().mean()), 120344)
        self.assertEqual(round(t.erreur_lissage_hl.abs().mean()), 99074)
        self.assertEqual(round(t.erreur_naif_hl.abs().mean()), 155748)

    def test_seuil_annuel(self):
        z = read("variations_civiles").query("modele=='Lissage additif'")
        self.assertAlmostEqual(z.ecart_points.abs().mean(), 5.275755, places=5)
        r = z[z.annee == 2027].iloc[0]
        self.assertEqual(round(r.seuil_fin_annee_hl), 2415426)
        self.assertAlmostEqual(r.seuil_fin_annee_hl + 4923116, r.prevision_hl, places=4)
        self.assertAlmostEqual(r.variation_estimee_pct, -0.935366, places=5)
        self.assertTrue(np.isnan(r.observe_hl))

    def test_scores_du_rapport(self):
        x = self.scores.query(
            "serie=='Total' and periode=='Année civile' and groupe=='Juillet'"
        ).set_index("modele")
        self.assertEqual(round(x.loc["Lissage additif", "mae_hl"]), 628238)
        self.assertEqual(round(x.loc["Naïf saisonnier", "mae_hl"]), 631614)
        self.assertEqual(x.mae_hl.idxmin(), "Moyenne sur 3 ans")
        self.assertEqual(x.loc["Moyenne sur 3 ans", "surestimations"], 4)
        r = read("influence_civile").query("modele=='Lissage additif'")
        self.assertEqual((r.gain_sans_hl < 0).sum(), 3)
        self.assertEqual(round(r.gain_hl.mean()), 3376)
