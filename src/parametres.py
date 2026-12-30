"""Décomposer les prévisions finales à partir des fonctions de la validation.

Le calcul ne modifie aucun modèle. Les paramètres sont exportés avec leur pleine
précision pour la vérification des équations du rapport et du carnet.
"""

import numpy as np
import pandas as pd

from previsions import SCALE, ajuster_lissage, ajuster_ridge, variables
from validation_temporelle import ROOT, OUT, ajuster_sarima, remplace2020, robuste

NOMS = [
    "Retard 1",
    "Retard 2",
    "Retard 12",
    "Moyenne 3",
    "Moyenne 12",
    "Sinus 1",
    "Cosinus 1",
    "Sinus 2",
    "Cosinus 2",
    "Sinus 3",
    "Cosinus 3",
]
GROUPES = ["Retards"] * 3 + ["Moyennes"] * 2 + ["Harmoniques"] * 6


def extraire(serie, x, proj):
    etats = []
    for nom, y in [
        ("Lissage additif", x),
        ("Lissage sans pic", remplace2020(x)),
        ("Lissage robuste", robuste(x)),
    ]:
        est = ajuster_lissage(y)
        niveau = est.level[-1] * SCALE
        saison = est.season[-12:] * SCALE
        for i, v in enumerate(saison):
            etats.append(
                (
                    serie,
                    nom,
                    i + 1,
                    (i + 7) % 12 + 1,
                    est.params["smoothing_level"],
                    est.params["smoothing_seasonal"],
                    niveau,
                    v,
                    proj[nom].iloc[i],
                )
            )
        np.testing.assert_allclose(
            est.forecast(17) * SCALE, proj[nom], atol=0.01, rtol=0
        )

    ar = []
    for intervention, nom in [(False, "SARIMA"), (True, "SARIMA intervention")]:
        modele = ajuster_sarima(x, serie, intervention)
        ar.append(
            (
                serie,
                nom,
                *modele.params[-3:-1],
                modele.params[0] * SCALE if intervention else np.nan,
                modele.params[-1] * SCALE**2,
            )
        )
        pred = (
            modele.forecast(17, exog=np.zeros((17, 1)) if intervention else None)
            * SCALE
        )
        np.testing.assert_allclose(pred, proj[nom], atol=0.01, rtol=0)

    # La contribution de chaque variable dépend du codage centré-réduit choisi.
    scaler, reg = ajuster_ridge(x)
    detail = []
    past = list(x)
    for h in range(1, 18):
        raw = variables(past, len(past))
        z = (raw - scaler.mean_) / scaler.scale_
        parts = z * reg.coef_
        pred = reg.intercept_ + sum(parts)
        for i, name in enumerate(NOMS):
            detail.append(
                (
                    serie,
                    h,
                    name,
                    GROUPES[i],
                    raw[i],
                    scaler.mean_[i],
                    scaler.scale_[i],
                    z[i],
                    reg.coef_[i],
                    parts[i],
                    reg.intercept_,
                    pred,
                )
            )
        past.append(pred)
    np.testing.assert_allclose(past[-17:], proj["Ridge harmonique"], atol=0.01, rtol=0)
    return etats, ar, detail


def main():
    det = pd.read_csv(ROOT / "data/processed/ventilation.csv").query(
        "code_dept in (11,34)"
    )
    frame = det.pivot_table(
        index="date", columns="categorie", values="analyse_hl", aggfunc="sum"
    ).astype(float)
    frame["Total"] = frame.sum(axis=1)
    f = pd.read_csv(OUT / "perspectives_mensuelles.csv")
    states, models, details = [], [], []
    for serie in frame:
        p = f[f.serie == serie].pivot(index="pas", columns="modele", values="prevu_hl")
        a, b, d = extraire(serie, frame[serie].to_numpy(), p)
        states.extend(a)
        models.extend(b)
        details.extend(d)
    for file, rows, cols in [
        (
            "etats_lissage",
            states,
            "serie modele pas mois alpha gamma niveau_hl saison_hl prevision_hl",
        ),
        (
            "coefficients_sarima",
            models,
            "serie modele theta theta_saisonnier intervention_hl variance_hl2",
        ),
        (
            "detail_ridge",
            details,
            "serie pas variable famille entree moyenne_apprentissage ecart_type entree_centree_reduite coefficient_hl contribution_hl constante_hl prevision_hl",
        ),
    ]:
        pd.DataFrame(rows, columns=cols.split()).to_csv(
            OUT / (file + ".csv"), index=False
        )


if __name__ == "__main__":
    main()
