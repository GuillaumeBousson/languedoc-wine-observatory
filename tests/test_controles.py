"""Contrôles croisés des données, des indicateurs et du tableau de bord."""

import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import json
import zlib
import base64

ROOT = Path(__file__).resolve().parents[1]


def read(n):
    return pd.read_csv(ROOT / "outputs" / (n + ".csv"))


class TestAudit(unittest.TestCase):
    def test_mars_2024(self):
        z = read("controle_national").set_index("ligne")
        self.assertEqual(len(z), 96)
        np.testing.assert_array_equal(
            z.igp_mars_implicite_hl.loc[25:].values,
            z.igp_mars_publie_hl.loc[:118].values,
        )
        self.assertEqual(z.igp_mars_implicite_hl.loc[25:].ne(0).sum(), 66)
        self.assertEqual(z.loc[33, "igp_mars_publie_hl"], 339953)
        self.assertEqual(z.loc[57, "igp_mars_publie_hl"], 339083)
        self.assertEqual(z.igp_mars_implicite_hl.sum(), 1298471)

    def test_mai_2025(self):
        z = read("controle_national")
        np.testing.assert_array_equal(
            z.sans_ig_avril_publie_hl, z.sans_ig_mai_publie_hl
        )
        self.assertEqual(
            (z.sans_ig_mai_publie_hl != z.sans_ig_mai_implicite_hl).sum(), 86
        )

    def test_vrac(self):
        z = read("vrac")
        self.assertEqual(len(z), 114)
        self.assertEqual(set(z.graphique), set(range(287, 294)) | {295, 297})
        self.assertEqual(
            z.loc[z.serie == "Dont IGP Oc"].set_index("couleur").graphique.to_dict(),
            {"Rouge": 293, "Rosé": 295, "Blanc": 297},
        )
        self.assertEqual(z[["c2024", "c2025", "c2026"]].count().sum(), 342)

    def test_sensibilite_juillet(self):
        a = read("comparaison_juillet")
        self.assertEqual(len(a), 250)
        for _, g in a.groupby(["serie", "modele", "horizon"]):
            for r in g.itertuples():
                others = g[g.origine != r.origine]
                expected = (others.naif_hl - others.observe_hl).abs().mean() - (
                    others.prevu_hl - others.observe_hl
                ).abs().mean()
                self.assertAlmostEqual(expected, r.gain_sans_cette_date_hl, places=4)
        l = a.query("serie=='Total' and modele=='Lissage additif' and horizon==12")
        self.assertAlmostEqual(l.gain_hl.mean(), 884, delta=1)
        self.assertEqual(l.gain_sans_cette_date_hl.lt(0).sum(), 3)

    def test_categories(self):
        a = read("pont_categories")
        s = a.groupby("annee").sum(numeric_only=True)
        for c in ["residuel_hl", "sorties_hl", "production_hl", "debut_hl"]:
            np.testing.assert_allclose(s[c], read("pont")[c], rtol=0, atol=0.01)
        self.assertAlmostEqual(
            a.query("annee==2025 and categorie=='IGP'").residuel_hl.item(),
            638616.8,
            places=2,
        )

    def test_stabilite(self):
        g = read("grille").query("ajustement!='Zéro'")
        self.assertEqual(len(g), 27)
        self.assertTrue(g.ecart_hl.gt(0).all())
        self.assertEqual(round(g.ecart_hl.min()), 310826)
        s = read("seuils")
        z = s.query("scenario=='Rythme inchangé' and offre=='Médian'").iloc[0]
        self.assertEqual(round(z.ecart_critique_hl), 163776)
        self.assertAlmostEqual(z.seuil_sorties_pct, 10.81, places=2)
        np.testing.assert_allclose(
            s.ecart_critique_hl + s.production_hl, s.sorties_hl, rtol=0, atol=0.01
        )
        self.assertTrue(
            (s.min_solde_hl <= s.med_solde_hl).all()
            and (s.med_solde_hl <= s.max_solde_hl).all()
        )

    def test_appariement(self):
        a = read("scenarios_apparies")
        self.assertEqual(len(a), 9)
        self.assertTrue(a.ecart_hl.gt(0).all())
        for z in a.itertuples():
            r = read("pont").set_index("campagne").loc[z.annee_reference]
            self.assertAlmostEqual(
                z.ecart_hl, r.proxy_2026_hl + r.residuel_hl - z.sorties_hl, places=3
            )

    def test_powerbi(self):
        a = json.loads((ROOT / "powerbi/Vignes.SemanticModel/model.bim").read_bytes())[
            "model"
        ]["tables"]
        noms = []
        for t in a:
            src = t["partitions"][0]["source"]["expression"][1]
            raw = json.loads(zlib.decompress(base64.b64decode(src.split('"')[1]), -15))
            self.assertGreater(len(raw), 0)
            self.assertTrue(all(len(r) == len(t["columns"]) for r in raw))
            noms.extend(m["name"] for m in t["measures"])
        self.assertEqual(len(noms), len(set(noms)))
        self.assertEqual(len({t["name"] for t in a}), 17)

    def test_exports_du_site(self):
        page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        d, _ = json.JSONDecoder().raw_decode(page.split("const D=", 1)[1])
        for nom in [
            "controle_national",
            "seuils",
            "comparaison_juillet",
            "pont_categories",
            "grille",
            "reperes",
            "performance",
        ]:
            self.assertEqual(len(d[nom]), len(read(nom)))
        self.assertEqual(sum(r["stock_hl"] is None for r in d["fiches"]), 3)

    def test_soldes_sous_projections_annuelles(self):
        centre = read("prospective").query("variation_pct==0").iloc[0]
        q = read("reperes").query("serie=='Total' and horizon==12").set_index("modele")
        soldes = (
            centre.debut_hl + centre.production_hl + centre.residuel_hl - q.prevu_hl
        )
        self.assertEqual(len(soldes), 9)
        self.assertTrue(soldes.gt(centre.debut_hl).all())
        self.assertAlmostEqual(soldes["Naïf saisonnier"], centre.solde_hl, places=2)
        self.assertEqual(round(soldes["Lissage additif"]), 4154740)
