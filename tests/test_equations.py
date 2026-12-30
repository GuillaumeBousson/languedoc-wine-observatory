"""Recomposer les trajectoires et les scores sans réutiliser les fonctions de prévision."""

import unittest
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def verifier(x, y):
    np.testing.assert_allclose(x, y, atol=0.01, rtol=0)


class TestEquations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = pd.read_csv(OUT / "perspectives_mensuelles.csv").pivot(
            index="pas", columns=["serie", "modele"], values="prevu_hl"
        )
        h = pd.read_csv(ROOT / "data/processed/ventilation.csv").query(
            "code_dept in (11,34)"
        )
        cls.x = h.pivot_table(
            index="date", columns="categorie", values="analyse_hl", aggfunc="sum"
        )
        cls.x["Total"] = cls.x.AOP + cls.x.IGP

    def test_references(self):
        for serie, valeurs in self.x.items():
            annees = valeurs.to_numpy()[-36:].reshape(3, 12)
            verifier(self.f[serie, "Naïf saisonnier"], np.resize(annees[-1], 17))
            verifier(
                self.f[serie, "Moyenne sur 3 ans"], np.resize(annees.mean(axis=0), 17)
            )

    def test_etats_et_somme(self):
        etats = pd.read_csv(OUT / "etats_lissage.csv")
        self.assertEqual(len(etats), 108)
        self.assertFalse(etats.duplicated(["serie", "modele", "mois"]).any())
        for cle, a in etats.sort_values("pas").groupby(["serie", "modele"]):
            self.assertEqual(a.mois.tolist(), list(range(8, 13)) + list(range(1, 8)))
            self.assertTrue(a.alpha.between(0, 1).all() and a.gamma.between(0, 1).all())
            reconstruit = a.niveau_hl + a.saison_hl
            verifier(reconstruit, a.prevision_hl)
            verifier(self.f[cle], np.resize(reconstruit.to_numpy(), 17))
        verifier(
            self.f["Total", "Somme des lissages"],
            self.f["AOP", "Lissage additif"] + self.f["IGP", "Lissage additif"],
        )

    def test_ridge(self):
        ridge = pd.read_csv(OUT / "detail_ridge.csv")
        self.assertEqual(len(ridge), 561)
        self.assertFalse(ridge.duplicated(["serie", "pas", "variable"]).any())
        for serie, v in self.x.items():
            hist = v.tolist()
            for h in range(1, 18):
                a = ridge.loc[(ridge.serie == serie) & (ridge.pas == h)].set_index(
                    "variable"
                )
                self.assertEqual(a.constante_hl.nunique(), 1)
                for k in (1, 2, 12):
                    verifier(a.loc[f"Retard {k}", "entree"], hist[-k])
                for k in (3, 12):
                    verifier(a.loc[f"Moyenne {k}", "entree"], np.mean(hist[-k:]))
                for k in (1, 2, 3):
                    angle = 2 * np.pi * k * len(hist) / 12
                    verifier(
                        a.loc[[f"Sinus {k}", f"Cosinus {k}"], "entree"],
                        [np.sin(angle), np.cos(angle)],
                    )
                z = (a.entree - a.moyenne_apprentissage) / a.ecart_type
                np.testing.assert_allclose(z, a.entree_centree_reduite, atol=1e-10)
                verifier(z * a.coefficient_hl, a.contribution_hl)
                prev = a.constante_hl.iloc[0] + (z * a.coefficient_hl).sum()
                verifier(prev, self.f.loc[h, (serie, "Ridge harmonique")])
                verifier(prev, a.prevision_hl)
                hist.append(prev)

    def test_sarima(self):
        s = pd.read_csv(OUT / "coefficients_sarima.csv")
        self.assertEqual(len(s), 6)
        self.assertFalse(s.duplicated(["serie", "modele"]).any())
        self.assertTrue(
            s.intervention_hl.notna().equals(s.modele.eq("SARIMA intervention"))
        )
        self.assertTrue(s.variance_hl2.gt(0).all())
        self.assertTrue((s[["theta", "theta_saisonnier"]].abs() < 1).all().all())
        # Après le dernier choc, les différences saisonnières deviennent constantes.
        for r in s.itertuples():
            pred = self.f[r.serie, r.modele].to_numpy()
            verifier(np.diff(pred[1:5]), np.diff(pred[13:17]))

    def test_scores_et_quantiles_civils(self):
        b = (
            pd.read_csv(OUT / "cumuls_calendrier.csv")
            .query("periode=='Année civile'")
            .dropna(subset=["observe_hl"])
        )
        scores = pd.read_csv(OUT / "scores_calendrier.csv").query(
            "periode=='Année civile'"
        )
        for r in scores.itertuples():
            f = b.loc[(b.serie == r.serie) & (b.modele == r.modele)]
            if r.groupe == "Juillet":
                f = f.loc[pd.to_datetime(f.origine).dt.month.eq(7)]
            e = f.prevu_hl - f.observe_hl
            self.assertEqual(len(e), 4 if r.groupe == "Juillet" else 44)
            verifier(
                [e.mean(), e.abs().mean(), 100 * e.abs().sum() / f.observe_hl.sum()],
                [r.biais_hl, r.mae_hl, r.wape_pct],
            )
            volume = self.f[r.serie, r.modele].loc[6:17].sum()
            verifier(volume, r.prevu_hl)
            if r.groupe == "Toutes dates":
                verifier(volume - np.quantile(e, [0.9, 0.1]), [r.bas_hl, r.haut_hl])
