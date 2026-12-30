"""Comparer l'évolution des stocks et des sorties sur les quatre inventaires communs."""

from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "src/fonts"
INK = "#203337"
MUTED = "#506568"
PAPER = "#FAF9F5"
WINE = "#812845"
GREEN = "#10665E"


def style(name, size):
    files = {
        "regular": "dm-sans/DMSans_400Regular.ttf",
        "bold": "dm-sans/DMSans_700Bold.ttf",
        "title": "lora/Lora_700Bold.ttf",
    }
    return FontProperties(fname=FONTS / files[name], size=size)


def percent(value):
    return f"{value:+.1f} %".replace(".", ",").replace("-", "−")


def main():
    df = pd.read_csv(ROOT / "data/processed/bilan_11_34.csv").dropna(
        subset=["stock_hl"]
    )
    years = df.campagne.str[-4:].astype(int)
    assert list(years) == [2023, 2024, 2025, 2026]
    fig = Figure(figsize=(10.8, 4.65), facecolor=PAPER)
    fig.text(
        0.047,
        0.875,
        "Les stocks ont diminué d’un tiers en trois ans",
        fontproperties=style("title", 20),
        color=INK,
    )
    fig.text(
        0.048,
        0.797,
        "Aude et Hérault   /   Vins AOP et IGP   /   Base 100 en juillet 2023",
        fontproperties=style("regular", 12),
        color=MUTED,
    )
    ax = fig.add_axes([0.096, 0.214, 0.64, 0.51], facecolor=PAPER)
    ax.set_xlim(2022.96, 2026.08)
    ax.set_ylim(62, 104)
    ax.set_axis_off()
    for v in [70, 80, 90, 100]:
        ax.axhline(v, color="#C8D2CD", linewidth=1 if v == 100 else 0.6)
        ax.text(
            2022.9,
            v,
            str(v),
            ha="right",
            va="center",
            color=MUTED,
            fontproperties=style("regular", 11),
        )
    for year in years:
        ax.text(
            year,
            59,
            str(year),
            va="top",
            ha="center",
            fontproperties=style("bold", 11),
            color=INK,
        )
    for col, label, colour, marker in [
        ("sorties_hl", "Sorties sur 12 mois", GREEN, "o"),
        ("stock_hl", "Stocks au 31 juillet", WINE, "s"),
    ]:
        indices = df[col] * 100 / df[col].iloc[0]
        ax.plot(
            years,
            indices,
            color=colour,
            lw=2.9,
            marker=marker,
            ms=8,
            mec=PAPER,
            mew=1.5,
        )
        last = indices.iloc[-1]
        ax.text(
            2026.13,
            last + 2.4,
            label,
            va="center",
            color=colour,
            fontproperties=style("bold", 12),
        )
        ax.text(
            2026.13,
            last - 2.8,
            percent(last - 100),
            va="center",
            color=colour,
            fontproperties=style("bold", 15),
        )
    fig.text(
        0.048,
        0.046,
        "Source   Douanes, états 161 A et stocks à la production. Évolutions calculées entre 2023 et 2026.",
        fontproperties=style("regular", 10.1),
        color=MUTED,
    )
    dest = ROOT / "reports/figures/stocks-sorties.png"
    dest.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(
        dest, dpi=190, metadata={"Author": "Guillaume Bousson", "Software": None}
    )


def annee_civile():
    m = (
        pd.read_csv(ROOT / "outputs/mois_civils.csv")
        .query("serie=='Total' and modele=='Lissage additif'")
        .sort_values("mois")
    )
    assert len(m) == 12
    fig = Figure(figsize=(10.8, 5.25), facecolor=PAPER)
    fig.text(
        0.046,
        0.876,
        "Douze mois de prévision, deux campagnes",
        color=INK,
        fontproperties=style("title", 20),
    )
    fig.text(
        0.048,
        0.807,
        "Aude et Hérault   /   Sorties de chais AOP et IGP en milliers d’hectolitres",
        color=MUTED,
        fontproperties=style("regular", 12),
    )
    ax = fig.add_axes([0.09, 0.205, 0.871, 0.45], facecolor=PAPER)
    ax.set_ylim(0, 840)
    ax.set_xlim(0.4, 12.6)
    ax.set_axis_off()
    for v in range(0, 801, 200):
        ax.axhline(v, color="#CFD6D1", lw=0.8, zorder=0)
        ax.text(
            0.31,
            v,
            str(v),
            ha="right",
            va="center",
            color=MUTED,
            fontproperties=style("regular", 10),
        )
    ax.bar(
        m.mois - 0.2, m.observe_2026_hl / 1000, 0.37, color=WINE, label="2026 observé"
    )
    ax.bar(
        m.mois - 0.2,
        m.estime_2026_hl / 1000,
        0.37,
        color="#f7e5cd",
        hatch="///",
        edgecolor="#A66D25",
        label="2026 estimé",
    )
    ax.bar(m.mois + 0.2, m.prevu_2027_hl / 1000, 0.37, color=GREEN, label="2027 prévu")
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(-0.055, 1.05),
        ncol=3,
        frameon=False,
        borderaxespad=0,
        prop=style("bold", 11.8),
        labelcolor=INK,
    )
    for i, lab in enumerate(
        [
            "Janv.",
            "Févr.",
            "Mars",
            "Avr.",
            "Mai",
            "Juin",
            "Juil.",
            "Août",
            "Sept.",
            "Oct.",
            "Nov.",
            "Déc.",
        ],
        1,
    ):
        ax.text(
            i,
            -42,
            lab,
            ha="center",
            va="top",
            fontproperties=style("regular", 11),
            color=INK,
        )
    fig.text(
        0.048,
        0.055,
        "Source   Douanes, états 161 A jusqu’en juillet 2026. Lissage saisonnier sans tendance pour les mois suivants.",
        color=MUTED,
        fontproperties=style("regular", 10),
    )
    fig.savefig(
        ROOT / "reports/figures/sorties-2027.png",
        dpi=180,
        metadata={"Author": "Guillaume Bousson", "Software": None},
    )


if __name__ == "__main__":
    main()
    annee_civile()
