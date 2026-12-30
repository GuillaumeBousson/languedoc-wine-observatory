import os
import re
from pathlib import Path

import pandas as pd
from matplotlib import get_data_path
from formules import formules
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

os.chdir(Path(__file__).resolve().parents[1])
total = 25
for fam, file in [
    ("Sans", "dm-sans/DMSans_400Regular"),
    ("Bold", "dm-sans/DMSans_700Bold"),
    ("Ser", "lora/Lora_400Regular"),
    ("It", "lora/Lora_400Regular_Italic"),
    ("Tit", "lora/Lora_700Bold"),
]:
    fm.registerFont(TTFont(fam, "src/fonts/" + file + ".ttf"))
# Les variantes latines de DM Sans ne contiennent pas les lettres grecques.
for style, suffixe in [("Sans", ""), ("Bold", "-Bold")]:
    police = Path(get_data_path()) / "fonts" / "ttf" / f"DejaVuSans{suffixe}.ttf"
    fm.registerFont(TTFont("Math" + style, str(police)))


def police_texte(txt, font):
    if font in ("Sans", "Bold") and re.search("[α-ωΑ-Ω]", txt):
        return "Math" + font
    return font


W, H = A4
X = 43
R = W - X
M = R - X
c = canvas.Canvas("reports/etude-viticole.pdf", pagesize=A4)
c.setTitle("Sorties de chais | Aude et Hérault • Étude économique et prévisions")
c.setAuthor("Guillaume Bousson")
wine = "#722240"
teal = "#11655C"
ink = "#202931"
grey = "#52606A"
pale = "#F2F5F2"
cream = "#F8F3EC"
line = "#D3DCD7"
mute = "#F5E9EC"
white = "#FFFFFF"


def rect(x, y, w, h, co):
    c.setFillColor(HexColor(co))
    c.rect(x, H - y - h, w, h, stroke=0, fill=1)


def ligne(x, y, x2, y2, co=line, w=0.7):
    c.setLineWidth(w)
    c.setStrokeColor(HexColor(co))
    c.line(x, H - y, x2, H - y2)


def t(x, y, txt, size=11, font="Sans", co=ink, align="left"):
    c.setFillColor(HexColor(co))
    font = police_texte(txt, font)
    c.setFont(font, size)
    fn = {
        "right": c.drawRightString,
        "left": c.drawString,
        "center": c.drawCentredString,
    }[align]
    fn(x, H - y, txt)
    if align == "left" and x + fm.stringWidth(txt, font, size) > W - 24:
        print("OVER", num, txt)


def wrap(txt, width, sz, font):
    # Garder les milliers, les unités et les signes de ponctuation avec leur mot.
    txt = re.sub(r"(?<=\d) (?=\d{3}\b|%|hl\b|ha\b|millions?\b)", "\u00a0", txt)
    txt = re.sub(r" (?=[?!:])", "\u00a0", txt)
    lines = []
    line = ""
    for word in txt.split(" "):
        trial = f"{line} {word}" if line else word
        if line and fm.stringWidth(trial, police_texte(trial, font), sz) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def p(y, txt, width=M, size=11.15, font="Sans", co=ink, x=X, lead=16.5):
    for s in wrap(txt, width, size, font):
        t(x, y, s, size, font, co)
        y += lead
    return y


def title(y, txt):
    t(X, y, txt, 15.2, "Tit", wine)
    return y + 23


def block(y, name, txt):
    return p(title(y, name), txt) + 14


def call(y, name, txt):
    h = 45 + 15.6 * len(wrap(txt, M - 36, 10.8, "Sans"))
    rect(X, y, M, h, cream)
    rect(X, y, 3, h, wine)
    t(X + 17, y + 21, name, 11.1, "Bold", wine)
    p(y + 40, txt, M - 36, 10.8, "Sans", ink, X + 17, 15.6)
    return y + h + 18


def table(y, rows, widths, right=(), sz=10.4, liens_annexe=False):
    assert abs(sum(widths) - M) < 1
    for j, row in enumerate(rows):
        f = "Bold" if j == 0 else "Sans"
        cells = [wrap(r, w - 16, sz, f) for r, w in zip(row, widths)]
        h = max(map(len, cells)) * 14 + 13
        if j == 0 or j % 2 == 1:
            rect(X, y, M, h, wine if j == 0 else pale)
        x = X
        for i, cell in enumerate(cells):
            lien = liens_annexe and j > 0 and i == len(cells) - 1
            if lien:
                c.linkRect(
                    "",
                    "page-" + row[-1],
                    (x, H - y - h, x + widths[i], H - y),
                    relative=0,
                    thickness=0,
                )
            for k, v in enumerate(cell):
                t(
                    x + widths[i] - 8 if i in right else x + 8,
                    y + 17 + k * 14,
                    ("p. " + v + "  ›") if lien else v,
                    sz,
                    "Bold" if lien else f,
                    white if j == 0 else (teal if lien else ink),
                    "right" if i in right else "left",
                )
            x += widths[i]
        y += h
    ligne(X, y, R, y)
    return y + 24


def page(n, section, heading, sub):
    global num
    num = n
    c.bookmarkPage(f"page-{n}")
    c.addOutlineEntry(heading, f"page-{n}")
    t(X, 38, "VITICULTURE     /     ÉTUDE INDÉPENDANTE", 9, "Bold", teal)
    t(R, 38, section.upper(), 9, "Bold", wine, "right")
    ligne(X, 51, R, 51)
    y = 90
    for z in wrap(heading, M, 24.5, "Tit"):
        t(X, y, z, 24.5, "Tit", wine)
        y += 31
    y = p(y - 1, sub, M, 12, "Ser", grey, X, 18)
    return y + 16


def end(y, ref):
    print(num, round(y), "!" if y > 768 else "")
    assert y < 782
    if total == 25 and num in (1, 8, 19):
        t(R - 80, 818, "Méthodes et équations   ›   p. 20", 8.6, "Bold", teal, "right")
        c.linkRect(
            "", "page-20", (R - 232, H - 825, R - 75, H - 806), relative=0, thickness=0
        )
    ligne(X, 782, R, 782)
    t(X, 798, ref, 8.35, "Sans", grey)
    t(
        X,
        818,
        "AUDE   /   HÉRAULT                                         30 DÉCEMBRE 2026",
        8.4,
        "Bold",
        teal,
    )
    t(R, 818, "%02i    /    %02i" % (num, total), 9, "Bold", wine, "right")
    c.showPage()


def chart(y, labels, sets, low, hi, step, unite, ht=132):
    x0 = X + 33
    x1 = R - 15
    top = y + 33

    def pos(i):
        return x0 + (x1 - x0) * i / (len(labels) - 1)

    def level(v):
        return top + ht * (hi - v) / (hi - low)

    t(X, y, unite, 9.3, "Bold", grey)
    xp = R
    for cap, co, vals in sets[::-1]:
        t(xp, y, cap, 9.5, "Bold", co, "right")
        xp -= fm.stringWidth(cap, "Bold", 9.5) + 9
        ligne(xp - 15, y - 3, xp, y - 3, co, 2.4)
        xp -= 33
    for v in range(low, hi + 1, step):
        t(x0 - 8, level(v) + 3, str(v), 8.5, "Sans", grey, "right")
        ligne(x0, level(v), x1, level(v))
    for i, z in enumerate(labels):
        t(pos(i), top + ht + 16, z, 8.4, "Sans", grey, "center")
    for cap, co, vals in sets:
        for i, v in enumerate(vals):
            if i > 0:
                ligne(pos(i - 1), level(vals[i - 1]), pos(i), level(v), co, 2)
        for i, v in enumerate(vals):
            c.setFillColor(HexColor(co))
            c.circle(pos(i), H - level(v), 2.6, stroke=0, fill=1)
    return top + ht + 45


d = Path("data/processed")
b = pd.read_csv(d / "bilan_11_34.csv")
num = 1
c.bookmarkPage("page-1")
c.addOutlineEntry("Sorties de chais dans l’Aude et l’Hérault", "page-1")
rect(0, 0, W, 258, wine)
t(X, 40, "GUILLAUME BOUSSON     /     ÉTUDE ÉCONOMIQUE", 9.7, "Bold", white)
t(R, 40, "30.12.2026", 9.7, "Bold", white, "right")
ligne(X, 56, R, 56, "#A66D83")
t(X, 114, "Prévoir les sorties de chais", 33, "Tit", white)
t(X, 158, "dans l’Aude et l’Hérault", 32, "It", white)
p(
    199,
    "Vins AOP et IGP  •  Dix campagnes observées  •  Campagne 2026-2027 et année 2027",
    M,
    11.4,
    "Sans",
    white,
)
t(
    X,
    230,
    "Étude indépendante  •  Douanes, DRAAF Occitanie et conseil de bassin",
    10.3,
    "Sans",
    "#F6DCE5",
)
for i, (a, v) in enumerate(
    [
        ("MOIS PAR SÉRIE", "120"),
        ("SORTIES 2025-2026", "−2,04 %"),
        ("STOCKS AU 31 JUILLET", "−20,33 %"),
    ]
):
    xx = X + i * 177
    t(xx, 292, a, 8.6, "Bold", grey)
    t(xx, 326, v, 23, "Tit", teal)
t(
    X,
    350,
    "Évolutions annuelles sur les deux départements réunis. Stocks à la production au 31 juillet 2026.",
    9.4,
    "Sans",
    grey,
)
y = chart(
    393,
    [f"{y % 100:02d}/{(y + 1) % 100:02d}" for y in range(2016, 2026)],
    [("AOP + IGP", wine, list(b.sorties_hl / 1e6))],
    7,
    10,
    1,
    "Sorties de chais par campagne, en millions d’hectolitres",
    116,
)
y = block(
    y + 5,
    "La récolte 2026 va-t-elle reconstituer les stocks ?",
    "Au 31 juillet 2026, les producteurs détenaient 3,20 millions d’hl. Si les sorties restent stables, le stock pourrait atteindre 3,93 à 4,28 millions d’hl un an plus tard. Cette fourchette suppose une composition médiane de la récolte et reprend les écarts comptables des trois derniers bilans.",
)
y = p(
    y,
    "Pour 2027, le lissage saisonnier donne 7,34 millions d’hl. Faute de relevés départementaux après juillet 2026, le sens de la variation annuelle reste incertain. Les pages 15 à 18 montrent ce qui pourrait changer ce diagnostic.",
    M,
    10.7,
    "Sans",
    grey,
)
end(
    y,
    "Source des données • DGDDI, états 161 A et déclarations de stocks. Calculs du projet, en hectolitres (hl).",
)


def lire(nom):
    return pd.read_csv("outputs/" + nom + ".csv")


def fr(x, n=0):
    return f"{x:,.{n}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def signe(x, n=0):
    return ("+" if x > 0 else "") + fr(x, n)


def ref(y, texte):
    return p(y, texte, M, 10.15, "Sans", grey, X, 14.4) + 9


def bullets(y, rows):
    return table(y, rows, [140, 184, M - 324], sz=10)


S = lire("performance")


def wape(cat, m, h, k="Ensemble"):
    return (
        S[(S.serie == cat) & (S.modele == m) & (S.horizon == h) & (S.groupe == k)]
        .iloc[0]
        .wape
    )


def pct(x):
    return "n.d." if pd.isna(x) else signe(x, 2) + " %"


def per(x):
    return fr(x, 2) + " %"


def selection(y):
    f = lire("fiches")
    rows = [["Sélection", "Codes", "2025 en hl", "2026 en hl", "Sur un an"]]
    for r in f[f.annee == 2026].itertuples():
        rows.append(
            [
                r.produit,
                str(r.n),
                fr(r.avant),
                "Masqué" if pd.isna(r.stock_hl) else fr(r.stock_hl),
                pct(r.variation_pct),
            ]
        )
    return table(y, rows, [156, 60, 98, 99, M - 413], (1, 2, 3, 4), 10.2)


def marche(y):
    rows = [["Vrac IGP", "Contrats à S17", "Prix de novembre", "Part IGP Oc à S17"]]
    for a in lire("point_marche").itertuples():
        rows.append(
            [a.couleur, pct(a.contrats_pct), pct(a.prix_nov_pct), per(a.part_oc_pct)]
        )
    return table(y, rows, [121, 111, 135, M - 367], (1, 2, 3))


def scenarios(y):
    rows = [
        [
            "Volume de sorties",
            "Évolution",
            "Sorties en hl",
            "Solde en hl",
            "Écart de stock",
        ]
    ]
    for a in lire("prospective").itertuples():
        rows.append(
            [
                a.scenario,
                pct(a.variation_pct),
                fr(a.sorties_hl),
                fr(a.solde_hl),
                signe(a.ecart_hl),
            ]
        )
    return table(y, rows, [139, 74, 96, 98, M - 407], (1, 2, 3, 4), 9.9)


assert (
    b.sorties_hl.iat[-1] == 7488948
    and round(wape("Total", "Lissage robuste", 12), 2) == 4.59
)
assert round(lire("prospective").solde_hl.iloc[1]) == 4004334
y = page(
    2,
    "01   /   Périmètres",
    "Quel chiffre pour quelle décision ?",
    "Les Douanes publient les sorties par département. Pour une interprofession, la question se pose à l’échelle des dénominations. Quelles données permettent de passer de l’une à l’autre ?",
)
y = bullets(
    y,
    [
        ["Champ", "Indicateur", "Décision éclairée"],
        [
            "Bassin élargi",
            "Données régionales de marché et de récolte. Comparaison des flux des 11, 30, 34 et 66.",
            "Situer la conjoncture et identifier les couleurs à surveiller.",
        ],
        [
            "Aude et Hérault",
            "Sorties mensuelles des récoltants et négociants vinificateurs, AOP et IGP.",
            "Estimer les sorties de campagne et de l’année 2027.",
        ],
        [
            "Cinq dénominations du CIVL",
            "Inventaires au 31 juillet sur onze codes de produits sélectionnés.",
            "Formuler des demandes ciblées aux opérateurs sur les lots disponibles.",
        ],
    ],
)
y = block(
    y,
    "Trois dates à retenir",
    "La campagne 2025-2026 va du 1er août 2025 au 31 juillet 2026. Les Douanes en ont publié le bilan le 25 septembre. La projection d’août 2026 à juillet 2027 a donc été reconstituée après cette publication, avec les données arrêtées à juillet.",
)
y = block(
    y,
    "Des périmètres qui se recoupent en partie",
    "L’IGP Aude figure parmi les 35 dénominations du CIVL. Dans ce département, les sorties d’IGP incluent aussi le Pays d’Oc, qui relève d’Inter Oc. Les états 161 A ne permettent donc pas d’isoler la part du CIVL. La comparaison entre quatre départements couvre aussi un territoire différent de celui d’InterSud.",
)
y = call(
    y,
    "Quelles données manquent pour une décision par appellation ?",
    "Pour prévoir les sorties par dénomination, il faudrait disposer des déclarations mensuelles par produit et couleur, des contrats à livrer, des reclassements et des sorties non commerciales.",
)
end(
    y,
    "Périmètres • Article 1-1 de l’arrêté de reconnaissance du CIVL, accord Inter Oc, Douanes. Liens en page 19.",
)
y = page(
    3,
    "02   /   Bilan",
    "Deux départements, deux trajectoires",
    "En 2025-2026, les sorties baissent de 186 674 hl dans l’Aude. La hausse de 31 075 hl dans l’Hérault ne compense qu’une partie du recul. Au total, 155 599 hl de moins sont sortis des chais.",
)
y = table(
    y,
    [
        ["Sorties en hl", "2024-2025", "2025-2026", "Écart", "Variation"],
        ["Aude • AOP", "819 047", "749 153", "−69 894", "−8,53 %"],
        ["Aude • IGP", "2 941 766", "2 824 986", "−116 780", "−3,97 %"],
        ["Hérault • AOP", "476 239", "472 448", "−3 791", "−0,80 %"],
        ["Hérault • IGP", "3 407 495", "3 442 361", "+34 866", "+1,02 %"],
        ["Ensemble", "7 644 547", "7 488 948", "−155 599", "−2,04 %"],
    ],
    [136, 100, 100, 85, M - 421],
    (1, 2, 3, 4),
)

y = block(
    y,
    "Où la baisse est-elle la plus forte ?",
    "Les IGP de l’Aude expliquent 75 % du recul net en volume. Sur les deux départements réunis, la baisse relative est plus prononcée en AOP (−5,69 %) qu’en IGP (−1,29 %). Les sorties des quatre départements reculent de 2,85 %. Ce comparateur inclut le Gard entier.",
)
y = block(
    y,
    "Une disponibilité initiale réduite",
    "La production AOP et IGP étudiée recule de 8,77 % entre les récoltes 2024 et 2025. Les stocks à la production passent de 4,01 à 3,20 millions d’hl au 31 juillet, soit de 6,30 à 5,12 mois de sorties moyennes passées. Cette comparaison ignore la saisonnalité et la récolte à venir.",
)
y = block(
    y,
    "Les rouges concentrent 61 % de la baisse des stocks",
    "Les IGP rouges des deux départements perdent près de 386 000 hl. Dans l’Aude, le stock de l’ensemble des IGP recule de 26,59 %. Une livraison au négoce, une transformation ou une disponibilité moindre peuvent influer sur les flux. La consommation finale reste inconnue.",
)
y = call(
    y,
    "Priorité de suivi",
    "La baisse des stocks de rouge mérite un examen par dénomination. Quelle part reste disponible une fois déduits les lots déjà réservés ? La réponse aiderait à interpréter le recul des sorties.",
)
end(
    y,
    "Source • DGDDI, sorties, production hors VSI / VCI et stocks à la production. Calculs avant arrondi.",
)
y = page(
    4,
    "03   /   Qualité",
    "Une anomalie qui inverse le diagnostic",
    "En mars 2024, toute la colonne des IGP paraît décalée d’une ligne. Les cumuls permettent de reconstituer les volumes de l’Aude et de l’Hérault.",
)
y = table(
    y,
    [
        ["Mars 2024, en hl", "Aude", "Hérault"],
        ["AOP publiées", "72 470", "53 807"],
        ["IGP publiées", "120", "0"],
        ["Cumul IG à fin mars", "2 760 027", "2 745 699"],
        ["Cumul des mois antérieurs", "2 347 604", "2 352 809"],
        ["Flux IG obtenu par différence", "412 423", "392 890"],
        ["IGP implicites si les AOP sont exactes", "339 953", "339 083"],
        ["IGP inscrites une ligne plus haut", "339 953", "339 083"],
    ],
    [276, 111, M - 387],
    (1, 2),
)
y = call(
    y,
    "Impact sur le bilan 2023-2024",
    "Sur les deux départements, la somme des colonnes mensuelles AOP et IGP atteint 7 846 449 hl, en baisse de 7,15 %. Les cumuls IG donnent 8 525 365 hl, en hausse de 0,88 %. Ces 678 916 hl d’écart changent le sens du bilan annuel.",
)
y = block(
    y,
    "Un décalage visible sur les 95 lignes comparables",
    "Pour chacune des 95 lignes comparables, l’IGP calculée par différence correspond à la colonne C de la ligne précédente. Parmi ces valeurs, 66 sont non nulles. Les cellules C33 et C57 correspondent aux volumes reconstitués pour l’Aude et l’Hérault. Cette lecture reste une hypothèse.",
)
y = block(
    y,
    "En mai 2025, un autre écart concerne les vins sans IG",
    "Les 96 valeurs de la colonne F sont identiques à celles d’avril. Pour 86 lignes, elles divergent du flux calculé sur les cumuls de mai. Les 96 sommes AOP et IGP concordent avec les cumuls IG. La série étudiée reste inchangée.",
)
end(
    y,
    "Source • DGDDI, états 161 A de mars 2024, avril et mai 2025. Relevé des 96 lignes dans controle_national.csv.",
)
y = page(
    5,
    "04   /   Dénominations",
    "Le détail des produits change la lecture",
    "Dans l’Aude, les stocks d’IGP ont reculé de 26,59 % en un an. Sur les trois codes suivis en Vallée du Paradis, ils ont augmenté de 6,94 %. D’où vient cette différence ?",
)
y = selection(y)
y = block(
    y,
    "Vallée du Paradis et Pays Cathare",
    "Le rosé de Vallée du Paradis passe de 433 à 717 hl. Il explique à lui seul la hausse nette de la sélection, tandis que le rouge recule. Pour Pays Cathare, le rouge gagne 422 hl et explique la progression. Ces variations concernent de petits volumes. Demander quels lots sont déjà réservés.",
)
y = block(
    y,
    "Faugères et Picpoul de Pinet",
    "À Faugères, le rouge perd 7 511 hl sur les 7 907 hl de recul des trois codes. Pour Picpoul de Pinet, seul le code 1B512 est suivi. Il progresse de 1 220 hl. La ligne distincte Languedoc Picpoul de Pinet reste exclue.",
)
y = block(
    y,
    "Muscat de Lunel",
    "Les Douanes ont masqué le stock de 2026 pour le code retenu. Sa variation reste donc inconnue. Dès qu’un code est confidentiel, le total de la sélection reste lui aussi indisponible.",
)
y = call(
    y,
    "Une liste fixe de produits",
    "Le tableau décrit onze codes des Douanes et les deux derniers inventaires du 31 juillet. Les autres codes, notamment les lignes par cépage, restent hors sélection. Aucune somme entre inventaires et stocks départementaux. Les sorties par dénomination ne sont pas observées.",
)
end(
    y,
    "Sources • DGDDI, stocks à la production par produit. Liste, année et ligne source dans outputs/stock_codes.csv.",
)
y = page(
    6,
    "05   /   Marchés",
    "Le rosé gagne en volume, le rouge recule",
    "À dix-sept semaines de campagne, le volume de vrac IGP contractualisé dans l’ancien Languedoc-Roussillon évolue peu au total. L’écart entre le rouge et le rosé atteint près de 27 points.",
)
y = marche(y)
y = ref(
    y - 8,
    "Variations sur un an des volumes cumulés à la semaine 17 et des prix de novembre 2026. La dernière colonne rapporte le volume des contrats IGP Oc à celui de toutes les IGP de même couleur. Prix agrégé non calculé.",
)
y = block(
    y,
    "Le poids du Pays d’Oc",
    "L’IGP Oc représente 83,65 % du volume des contrats IGP du tableau. Ce ratio ne peut être extrapolé ni à l’Aude seule, ni aux sorties de chais. Le recul du prix moyen du rosé accompagne une hausse de ses volumes. Vérifier les cépages et la composition des lots avant de conclure à un effet prix.",
)
y = block(
    y,
    "Des débouchés extérieurs sous pression",
    "À fin septembre 2026 sur douze mois, les exportations du Languedoc-Roussillon reculent de 4,9 % en volume et de 7,2 % en valeur. En grande distribution française, les volumes de vins tranquilles régionaux diminuent de 1,9 % sur douze mois à la période 10 de 2026. Le recul des AOC régionales atteint 8,3 %.",
)
y = call(
    y,
    "Deux indicateurs à demander",
    "Pour le rouge, suivre les contrats encore à livrer par rapport au stock libre. Pour le rosé, vérifier le prix à composition de lots comparable. Les périodes et les périmètres diffèrent entre transactions de vrac, exportations et ventes en magasin.",
)
end(
    y,
    "Sources • DRAAF, marché du vrac publié le 21 décembre. Conseil de bassin du 30 novembre, p. 13 et 18.",
)
y = page(
    7,
    "06   /   Séries mensuelles",
    "Un pic en 2020, un recul en 2024",
    "Sur dix campagnes, les sorties de juin dépassent en moyenne celles de décembre de 305 253 hl. La saisonnalité explique une partie des écarts entre les mois. Que reste-t-il une fois cet effet pris en compte ?",
)
a = lire("saisonnalite")
labels = [
    "Août",
    "Sept.",
    "Oct.",
    "Nov.",
    "Déc.",
    "Janv.",
    "Févr.",
    "Mars",
    "Avril",
    "Mai",
    "Juin",
    "Juil.",
]
y = chart(
    y + 4,
    labels,
    [
        ("Moyenne", wine, list(a["mean"] / 1000)),
        ("Médiane", teal, list(a["median"] / 1000)),
    ],
    400,
    900,
    100,
    "Milliers d’hl par mois",
    95,
)
y = table(
    y,
    [
        ["Total, en hl", "Observé", "Moyenne antérieure¹", "Écart"],
        ["Juin 2020", "1 126 778", "745 276", "+381 502"],
        ["Juillet 2020", "1 226 748", "782 310", "+444 438"],
        ["Deux mois", "2 353 526", "1 527 586", "+825 940"],
    ],
    [127, 115, 146, M - 388],
    (1, 2, 3),
)
y = ref(
    y - 7,
    "¹ Même mois des trois campagnes précédentes. Comparaison descriptive, sans réécriture des observations.",
)
y = block(
    y,
    "Une distillation documentée, une ventilation inconnue",
    "InterSud fait état de 266 709 hl distillés en Pays d’Oc sur ces deux mois. Les états départementaux ne précisent pas quels mouvements relèvent de la distillation. La part du pic qui lui revient reste donc inconnue.",
)
y = call(
    y,
    "Un changement de niveau possible en mai 2024",
    "En autorisant jusqu’à deux changements de niveau avec saisonnalité fixe, le critère BIC retient juin 2020 et mai 2024 sur le total. La seconde date reste la même après neutralisation du pic. Les résultats par segment diffèrent. Aucune cause ne peut être déduite des dates seules.",
)
end(
    y,
    "Calculs • Décomposition STL, régressions mensuelles et comparaison du BIC. InterSud, octobre 2020, p. 18.",
)
y = page(
    8,
    "07   /   Protocole",
    "Pourquoi comparer plusieurs méthodes ?",
    "En août 2025, 510 944 hl sont sortis des chais. Pour estimer août 2026, faut-il reprendre ce volume, tenir compte des dernières livraisons ou atténuer l’effet du pic de 2020 ?",
)
rows = [["Méthode", "Que fait le modèle ?", "Août 2026", "Annexe"]]
for nom, desc, section in [
    ("Naïf saisonnier", "Il reprend le dernier mois d’août connu.", 20),
    (
        "Moyenne sur 3 ans",
        "Il donne le même poids aux mois d’août de 2023, 2024 et 2025.",
        20,
    ),
    ("Lissage additif", "Il ajoute l’effet d’août au niveau estimé fin juillet.", 21),
    (
        "Somme des lissages",
        "Il additionne les prévisions des AOP et des IGP calculées séparément.",
        21,
    ),
    (
        "Lissage sans pic",
        "Il remplace juin et juillet 2020 avant d’estimer le lissage.",
        22,
    ),
    (
        "Lissage robuste",
        "Il limite l’influence des mois atypiques sur toute la série.",
        22,
    ),
    (
        "SARIMA",
        "Il relie les variations mensuelles et annuelles aux erreurs passées.",
        23,
    ),
    (
        "SARIMA intervention",
        "Il isole aussi un effet commun à juin et juillet 2020.",
        23,
    ),
    (
        "Ridge harmonique",
        "Il combine les volumes récents, leurs moyennes et les cycles saisonniers.",
        24,
    ),
]:
    volume = (
        lire("perspectives_mensuelles")
        .query("serie=='Total' and modele==@nom and pas==1")
        .prevu_hl.iloc[0]
    )
    rows.append([nom, desc, fr(volume) + " hl", str(section)])
y = table(y, rows, [120, 229, 103, M - 452], (2, 3), 9.75, liens_annexe=True)
y = block(
    y,
    "Quel modèle retenir ?",
    "Je retiens le lissage pour suivre le niveau récent. Il prévoit 19 557 hl de plus en août que la reconduction. Je conserve les deux repères car leurs erreurs restent proches.",
)
y = call(
    y,
    "Une comparaison chronologique",
    "Je commence avec cinq années de données, puis j’ajoute un mois à chaque estimation. Les neuf calculs ci-dessus utilisent les sorties arrêtées à juillet 2026. La page 15 examine séparément les données de marché publiées à l’automne.",
)
end(
    y,
    "Source • États 161 A des Douanes, Aude et Hérault. Équations et vérification des erreurs en annexe, pages 20 à 25.",
)
y = page(
    9,
    "08   /   Résultats",
    "Le classement change avec le calendrier",
    "Le lissage robuste obtient la plus faible erreur moyenne à douze mois sur les 49 dates réunies. Pour les cinq départs de juillet, le lissage additif et la reconduction sont presque à égalité.",
)
rows = [
    ["Total AOP et IGP", "6 mois", "12 mois", "Juillet à 6 mois", "Juillet à 12 mois"]
]
for z in (
    S.query('serie=="Total" and horizon==12 and groupe=="Ensemble"')
    .sort_values("wape")
    .itertuples()
):
    rows.append(
        [
            z.modele,
            *[
                per(wape("Total", z.modele, h, k))
                for k in ["Ensemble", "Juillet"]
                for h in [6, 12]
            ],
        ]
    )
y = table(y, rows, [159, 68, 71, 100, M - 398], (1, 2, 3, 4), 9.5)
y = ref(
    y - 5,
    "WAPE des cumuls. Somme des écarts absolus divisée par les volumes réalisés sur les mêmes fenêtres. Les deux premières colonnes chiffrées couvrent toutes les dates, les deux dernières cinq départs de juillet.",
)
y = block(
    y,
    "Les résultats par catégorie",
    "À douze mois, le lissage additif donne 6,15 % sur les AOP et 5,13 % sur les IGP. Leurs projections séparées atteignent 1 218 066 et 6 121 131 hl. Leur somme, 7 339 196 hl avant arrondis individuels, est proche de l’estimation directe de 7 338 542 hl.",
)
y = call(
    y,
    "Usage recommandé",
    "En suivi mensuel, comparer les lissages robuste et sans pic. Pour préparer la campagne, garder la reconduction des douze derniers mois comme référence et le lissage additif comme seconde estimation. La page suivante détaille ce choix.",
)
end(
    y,
    "Sources • outputs/performance.csv et outputs/reperes.csv. Le détail des IGP de mars 2024 reste sous hypothèse.",
)


y = page(
    10,
    "09   /   Départs de juillet",
    "Un gain de 884 hl résiste-t-il au test ?",
    "Sur cinq campagnes, le lissage additif fait mieux trois fois que la reconduction. La moyenne masque un écart de plus de 420 000 hl en faveur de la reconduction sur une seule campagne.",
)
juillet = (
    lire("comparaison_juillet")
    .query("serie=='Total' and horizon==12 and modele=='Lissage additif'")
    .sort_values("origine")
)
rows = [["Campagne", "Réalisé", "Reconduction", "Lissage", "Gain du lissage"]]
for a in juillet.itertuples():
    rows.append(
        [
            a.origine[:4] + "-" + a.fin[2:4],
            fr(a.observe_hl),
            fr(a.naif_hl),
            fr(a.prevu_hl),
            signe(a.gain_hl),
        ]
    )
y = table(y, rows, [91, 95, 111, 93, M - 390], (1, 2, 3, 4), 9.9)
y = ref(
    y - 6,
    "Volumes en hl. Gain = erreur absolue de la reconduction moins celle du lissage. Les écarts sont calculés avant arrondi. Une valeur négative favorise la reconduction.",
)
y = title(y + 5, "Que reste-t-il du gain si on retire une campagne du calcul ?")
x0 = X + 257
largeur = 172
ligne(x0, y + 3, x0, y + 119, grey, 1)
for k, z in enumerate(juillet.itertuples()):
    v = z.gain_sans_cette_date_hl
    a = x0 + largeur * v / 110000
    cy = y + 12 + k * 24
    t(X, cy + 3, "Sans " + z.origine[:4] + "-" + z.fin[2:4], 10.1, "Bold", ink)
    rect(min(a, x0), cy - 5, abs(a - x0), 10, teal if v > 0 else wine)
    t(
        a + (7 if v > 0 else -7),
        cy + 3,
        signe(v),
        9.4,
        "Bold",
        teal if v > 0 else wine,
        "left" if v > 0 else "right",
    )
t(x0, y + 133, "0", 9.1, "Bold", grey, "center")
y = ref(
    y + 152,
    "Gain moyen en hl sur les quatre campagnes restantes. Les prévisions sont conservées et seule la moyenne des erreurs est recalculée. Les barres à gauche du zéro favorisent la reconduction.",
)
y = call(
    y + 4,
    "Le classement change trois fois sur cinq",
    "En retirant 2024-2025, le lissage perd 70 729 hl en moyenne. En retirant 2022-2023, il gagne 106 795 hl. Avec cinq campagnes, le choix dépend trop d’une seule année pour écarter la méthode la plus simple.",
)
end(
    y,
    "Source • Calculs sur les états 161 A de la DGDDI. Résultats par date et par catégorie dans comparaison_juillet.csv.",
)


def erreur_chart(y):
    g = (
        lire("previsions_cumulees")
        .query('serie=="Total" and modele=="Lissage additif" and horizon==12')
        .dropna(subset=["observe_hl"])
    )
    t(X, y, "Écart prévu moins réalisé, en milliers d’hl", 9.4, "Bold", grey)
    t(R, y, "Surévaluation", 9.3, "Bold", wine, "right")
    t(R - 80, y, "Sous-évaluation", 9.3, "Bold", teal, "right")
    base = y + 76
    step = (M - 42) / len(g)
    for k in [-600, 0, 600, 1200]:
        yy = base - k * 0.047
        ligne(X + 34, yy, R, yy, line if k else grey)
        t(X + 28, yy + 3, fr(k), 8, "Sans", grey, "right")
    for j, z in enumerate(g.itertuples()):
        x = X + 35 + j * step
        vh = z.erreur_hl / 1000 * 0.047
        rect(x, min(base, base - vh), step - 1.6, abs(vh), wine if vh > 0 else teal)
        if j % 12 == 0:
            t(x + 2, base + 58, z.origine[0:4], 8.4, "Sans", grey, "center")
    return base + 84


y = page(
    11,
    "10   /   Incertitude",
    "Vingt-quatre surestimations de suite",
    "Le lissage additif surestime les cumuls annuels pour tous les départs d’août 2023 à juillet 2025. Les périodes se chevauchent et ne représentent que quelques campagnes.",
)
y = erreur_chart(y)
y = title(y, "Corriger les prévisions avec les erreurs déjà connues")
rows = [["MAE en hl", "6 mois • 38 cas", "12 mois • 26 cas", "12 mois • 3 juillets"]]
c0 = lire("corrections").query('serie=="Total"')
for key, nom in [
    ("brut", "Sans correction"),
    ("moyenne", "Moyenne passée"),
    ("mediane", "Médiane passée"),
    ("mobile12", "12 dernières erreurs"),
]:
    rows.append(
        [
            nom,
            *[
                fr(c0.query("methode==@key and horizon==@h and groupe==@k").mae.iat[0])
                for h, k in [(6, "Ensemble"), (12, "Ensemble"), (12, "Juillet")]
            ],
        ]
    )
y = table(y, rows, [135, 110, 125, M - 370], (1, 2, 3), 9.8)
y = block(
    y,
    "Pourquoi garder une estimation sans correction",
    "Sur 26 départs à douze mois, soustraire la moyenne des erreurs échues améliore 22 cas. Mais le résultat se dégrade pour deux des trois départs de juillet et à six mois en moyenne. Douze erreurs déjà échues sont requises pour comparer ces variantes.",
)
y = call(
    y,
    "L’avantage annuel reste fragile",
    "Le lissage additif gagne en moyenne 70 071 hl sur le naïf. À onze retards, le test HAC donne p = 0,060 et le test de Diebold-Mariano ajusté p = 0,157. Le bootstrap circulaire par blocs de douze mois donne une plage positive de 1 578 à 140 677 hl. Avec peu de campagnes, les conclusions dépendent de la méthode.",
)
end(
    y,
    "Calculs • Perte absolue. Test bilatéral, correction de Harvey, Leybourne et Newbold. Les dates repèrent les départs de juillet.",
)


def fig(y, ht=145):
    # La zone colorée est calibrée par pas avec les erreurs éligibles de ce pas.
    f = (
        lire("courbes")
        .query('serie=="Total" and modele=="Lissage additif"')
        .sort_values("pas")
    )
    a = list(lire("mensuel").volume_hl.iloc[-24:] / 1000)
    x = lambda i: X + 34 + (M - 48) * i / 35
    yp = lambda v: y + 30 + (900 - v) / 600 * ht
    t(X, y, "Milliers d’hl", 9.2, "Bold", grey)
    for i, (name, col) in enumerate(
        [
            ("Observé", wine),
            ("Lissage", teal),
            ("Naïf", "#AD7427"),
            ("Plage par mois", "#99CABB"),
        ]
    ):
        xx = X + 147 + 83 * i
        rect(xx, y - 7, 10, 6, col)
        t(xx + 14, y, name, 8.7, "Bold", grey)
    for k in [300, 450, 600, 750, 900]:
        ligne(x(0), yp(k), x(35), yp(k))
        t(x(0) - 7, yp(k) + 3, str(k), 8, "Sans", grey, "right")
    path = c.beginPath()
    coords = [(x(24 + i), yp(u / 1000)) for i, u in enumerate(f.haut)] + [
        (x(24 + i), yp(u / 1000)) for i, u in reversed(list(enumerate(f.bas)))
    ]
    path.moveTo(coords[0][0], H - coords[0][1])
    for xx, yy in coords[1:]:
        path.lineTo(xx, H - yy)
    path.close()
    c.setFillColor(HexColor("#D6ECE5"))
    c.drawPath(path, stroke=0, fill=1)
    for start, vs, co in [
        (0, a, wine),
        (24, a[-12:], "#AD7427"),
        (23, [a[-1]] + list(f.prevu_hl / 1000), teal),
    ]:
        if start == 24:
            c.setDash([3, 2])
        for i in range(1, len(vs)):
            ligne(x(start + i - 1), yp(vs[i - 1]), x(start + i), yp(vs[i]), co, 1.65)
        c.setDash([])
    c.setDash([2, 2])
    ligne(x(23.5), yp(900), x(23.5), yp(300), grey)
    c.setDash([])
    for j in range(0, 36, 4):
        t(
            x(j),
            yp(300) + 15,
            ["Août", "Déc.", "Avril"][j // 4 % 3] + " " + str(24 + (j + 7) // 12),
            7.8,
            "Sans",
            grey,
            "center",
        )
    return yp(300) + 38


def projection(y):
    rows = [
        ["Lissage additif", "Cumul en hl", "Borne basse", "Borne haute", "Couverture"]
    ]
    for z in (
        lire("reperes")
        .query('serie=="Total" and modele=="Lissage additif"')
        .itertuples()
    ):
        rows.append(
            [
                str(z.horizon) + " mois",
                fr(z.prevu_hl),
                fr(z.bas),
                fr(z.haut),
                "24 / 30" if z.horizon == 6 else "13 / 18",
            ]
        )
    return table(y, rows, [118, 102, 100, 100, M - 420], (1, 2, 3, 4), 9.8)


y = page(
    12,
    "11   /   Trajectoire",
    "Deux repères pour juillet 2027",
    "Le lissage projette 7,34 millions d’hl et la reconduction du dernier exercice 7,49 millions. L’écart de 150 406 hl est inférieur à l’erreur absolue moyenne du lissage à cet horizon, soit 414 635 hl.",
)
y = fig(y + 3, 110)
y = projection(y)
y = block(
    y,
    "Deux mois de 2020 déplacent la projection de 131 000 hl",
    "En remplaçant uniquement les deux mois atypiques de 2020 dans l’apprentissage, la projection remonte à 7,47 millions d’hl. Le lissage robuste donne 7,38 millions. Une baisse annuelle de 2 % reste une hypothèse fragile.",
)
y = block(
    y,
    "Comment lire les fourchettes",
    "On retire les quantiles 90 % et 10 % des erreurs signées échues après vingt cas au minimum. La zone du graphique est calculée séparément par mois. Le tableau utilise les erreurs des cumuls. Les bornes mensuelles ne s’additionnent pas.",
)
y = call(
    y,
    "Dès que les six mois d’août à janvier sont disponibles",
    "Si le cumul complet sort de la plage de 2,82 à 3,35 millions d’hl, vérifier les déclarations, les retards de livraison et les engagements. La couverture visée de 80 % ne vaut pas garantie. Tous les mois après juillet 2026 sont simulés.",
)
end(
    y,
    "Lecture • La ligne verticale sépare les observations de la projection. Origine statistique de juillet 2026.",
)
y = page(
    13,
    "12   /   Récolte et stocks",
    "Du rebond de la récolte aux volumes IG",
    "Au 1er novembre, la DRAAF estime 11,07 millions d’hl dans le bassin, soit +25 % sur 2025. L’Aude et l’Hérault représentent ensemble 8,00 millions d’hl, toutes catégories confondues.",
)
y = table(
    y,
    [
        ["Estimation 2026", "Aude", "Hérault", "Deux départements"],
        ["Toutes catégories", "3,29 M hl", "4,71 M hl", "8,00 M hl"],
        ["Part IG observée en 2025", "93,90 %", "92,53 %", "Variable par année"],
    ],
    [166, 87, 87, M - 340],
    (1, 2, 3),
)
y = block(
    y,
    "Trois hypothèses de composition",
    "Pour chaque département, diviser la production AOP et IGP hors VSI / VCI par la production totale déclarée de la même année. Appliquer les parts de 2023, 2024 et 2025 aux deux estimations départementales de 2026 puis sommer. La production IG simulée va de 7,26 à 7,45 millions d’hl, avec une médiane à 7,33. Les définitions et arrondis des deux sources peuvent différer.",
)
y = title(y, "Pourquoi le stock ne se déduit pas directement des sorties")
rows = [
    [
        "Campagne",
        "Stock initial",
        "Production IG",
        "Sorties IG",
        "Stock final",
        "Écart¹",
    ]
]
for z in lire("pont").itertuples():
    rows.append(
        [
            str(z.campagne) + "-" + str(z.campagne + 1)[-2:],
            *[
                fr(v / 1e6, 3)
                for v in [
                    z.debut_hl,
                    z.production_hl,
                    z.sorties_hl,
                    z.stock_hl,
                    z.residuel_hl,
                ]
            ],
        ]
    )
y = table(y, rows, [92, 82, 91, 79, 82, M - 426], (1, 2, 3, 4, 5), 9.25)
y = ref(
    y - 5,
    "¹ En millions d’hl. Écart = stock final − stock initial − production IG + sorties IG. Les stocks concernent la production. Les sorties couvrent aussi les négociants vinificateurs.",
)
y = call(
    y,
    "En 2025-2026, 71 % de l’écart concerne les IGP",
    "Les IGP représentent 638 617 hl sur les 899 581 hl d’écart, les AOP 260 964 hl. Les différences de champ, transferts et reclassements restent à documenter. L’écart mesure ce qui manque au rapprochement, sans identifier un flux physique précis.",
)
end(
    y,
    "Sources • DRAAF, prévision de récolte au 1er novembre publiée le 10 novembre 2026. DGDDI, colonnes H à J, L à N et U.",
)
y = page(
    14,
    "13   /   Décision",
    "Quel rythme stabiliserait le stock ?",
    "Avec une production IG et un écart comptable médians, il faudrait 8,30 millions d’hl de sorties pour stabiliser le stock, soit +10,81 %. La plus forte hausse des neuf évolutions observées atteint +8,12 %.",
)
y = scenarios(y)
y = ref(
    y - 6,
    "Stock initial + production IG + écart comptable − sorties. Les variantes des sorties reprennent les quantiles 10 % et 90 % des neuf variations annuelles. Ces scénarios n’ont pas de probabilités associées.",
)
y = block(
    y,
    "Une hausse dans les 27 cas fondés sur les écarts passés",
    "La plus faible hausse simulée atteint 310 826 hl. À sorties stables et production médiane, le stock reste inchangé pour un écart de 163 776 hl. L’annuler ramène le stock à 3,03 millions d’hl. Ce cas extrême sort des trois bilans observés.",
)
centre = lire("prospective").query("variation_pct==0").iloc[0]
q = lire("reperes").query("horizon==12 and serie=='Total'").set_index("modele")
stocks = centre.debut_hl + centre.seuil_hl - q.prevu_hl
y = block(
    y,
    "Quel effet aurait le choix du modèle de sorties ?",
    f"Aux hypothèses médianes, le stock simulé atteint {fr(stocks['Lissage additif'] / 1e6, 2)} millions d’hl avec le lissage additif et {fr(stocks['Naïf saisonnier'] / 1e6, 2)} millions avec la reconduction. Pour les neuf méthodes, il reste supérieur aux 3,20 millions de départ. Elles partagent le même historique et ne constituent pas neuf confirmations indépendantes.",
)
y = block(
    y,
    "Distillation et arrachage",
    "Les demandes au 25 novembre (53 848 hl dans l’Aude et 60 983 dans l’Hérault) ne prouvent pas la livraison. Éviter tout double compte. Les 4 640 ha associés aux paiements d’arrachage au 26 novembre ne chiffrent pas la perte de récolte.",
)
y = call(
    y,
    "Décision proposée à la commission",
    "À Faugères, quelle quantité de rouge reste disponible après les engagements en cours ? En Vallée du Paradis, quelle part du rosé est déjà réservée ? Le calendrier des enlèvements permettrait de distinguer les lots en attente de livraison des volumes encore à vendre.",
)
end(
    y,
    "Sources • Conseil de bassin du 30 novembre 2026, bilan des mesures, p. 7 et 10. Les 36 combinaisons figurent dans grille.csv.",
)
annual = lire("perspectives_annuelles").query("serie=='Total'").set_index("modele")
lis = "Lissage additif"
naif = "Naïf saisonnier"
central = annual.loc[lis]
stats = lire("scores_calendrier").query("serie=='Total' and periode=='Année civile'")
tests = stats.query("groupe=='Juillet'").sort_values("mae_hl")
bassin = lire("test_conjoncture").query("serie=='Total'").set_index("annee")
hist = lire("influence_civile").query("modele=='Lissage additif'").sort_values("fin")
monthly = (
    lire("mois_civils")
    .query("serie=='Total' and modele=='Lissage additif'")
    .sort_values("mois")
)
assert round(central.annee_2027_hl) == 7338542 and round(central.fin_2026_hl) == 2484716
assert (tests.n == 4).all() and len(tests) == 9


def calgraph(y, ht=118):
    colors = [wine, "#AD6E17", teal]
    for label, xx, color in zip(
        ["2026 observé", "2026 estimé", "2027 prévu"],
        [X + 195, X + 303, X + 412],
        colors,
    ):
        rect(xx, y - 7, 8, 8, color)
        t(xx + 12, y, label, 9, "Bold", ink)
    t(X, y, "Milliers d’hectolitres", 9.6, "Bold", grey)
    top = y + 20
    dx = (M - 30) / 12
    for v in range(0, 801, 200):
        yy = top + ht * (1 - v / 800)
        ligne(X + 27, yy, R, yy)
        t(X + 21, yy + 3, str(v), 8.8, "Sans", grey, "right")
    for j, (r, month) in enumerate(
        zip(
            monthly.itertuples(),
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
        )
    ):
        x = X + 29 + (j + 0.5) * dx
        t(x, top + ht + 15, month, 8.8, "Sans", grey, "center")
        for i, v in enumerate(
            [r.observe_2026_hl if j < 7 else r.estime_2026_hl, r.prevu_2027_hl]
        ):
            size = ht * v / 800000
            rect(
                x - 12 + 13 * i,
                top + ht - size,
                11.5,
                size,
                teal if i == 1 else colors[int(j >= 7)],
            )
    return top + ht + 39


def calendar_table(y):
    rows = [["Période", "Statut au 30 décembre", "Lissage", "Reconduction"]]
    for field, label, etat in [
        ("jan_juil_2026_hl", "Janv. à juil. 2026", "Observé"),
        ("fin_2026_hl", "Août à déc. 2026", "Estimé"),
        ("jan_juil_2027_hl", "Janv. à juil. 2027", "Prévu • fin de campagne"),
        ("fin_2027_hl", "Août à déc. 2027", "Prévu • campagne suivante"),
    ]:
        rows.append(
            [label, etat, fr(annual.loc[lis, field]), fr(annual.loc[naif, field])]
        )
    return table(y, rows, [125, 179, 93, M - 397], (2, 3), 9.7)


y = page(
    15,
    "14   /   Conjoncture",
    "Que sait-on de la fin de 2026 ?",
    "Les sept mois observés représentent 4,92 millions d’hl. Pour août à décembre, le lissage estime 2,48 millions d’hl et la reconduction 2,57 millions. Les données d’automne justifient-elles de revoir ces chiffres ?",
)
y = title(y, "Le signal de septembre porte sur douze mois")
y = (
    p(
        y,
        "Sur le bassin, les sorties commercialisables AOC et IGP passent de 8 035 666 à 7 495 422 hl sur douze mois à fin septembre (−6,72 %). Seuls août et septembre sont postérieurs à notre dernier relevé. Le territoire diffère et les volumes excluent notamment la distillation et les lies.",
    )
    + 11
)
y = title(y, "Que donnerait la même variation dans les deux départements ?")
rows = [
    [
        "Août à déc.",
        "Bassin¹",
        "Même période N−1",
        "Lissage",
        "Transposition",
        "Observé",
    ]
]
for an, r in bassin.iterrows():
    rows.append(
        [
            str(an),
            pct(r.taux_pct),
            fr(r.reconduction_hl),
            fr(r.lissage_hl),
            fr(r.transfert_hl),
            fr(r.observe_hl) if pd.notna(r.observe_hl) else "Inconnu",
        ]
    )
y = table(y, rows, [70, 65, 112, 83, 91, M - 421], (1, 2, 3, 4, 5), 9.3)
y = ref(
    y - 6,
    "¹ Variation annuelle à fin septembre. Pour chaque ligne, le test applique cette variation aux sorties des cinq mêmes mois de l’année précédente. Volumes en hl. Les données du bassin sont celles publiées en novembre 2026.",
)
y = call(
    y + 3,
    "Une erreur absolue moyenne de 120 344 hl sur trois fins d’année",
    "En valeur absolue, l’erreur moyenne atteint 99 074 hl pour le lissage et 155 748 hl pour la reconduction sur les mêmes dates. La transposition fait mieux que le lissage en 2024 seulement. Trois cas ne suffisent pas pour en tirer une règle.",
)
y = block(
    y,
    "Les contrats de vrac apportent un éclairage différent",
    "À la semaine 17, les volumes contractualisés en IGP reculent de 0,51 % sur un an. Appliquer ce taux aux sorties IGP donnerait 2,12 millions d’hl pour les cinq mois. Sur le seul cas vérifiable, en 2025, l’erreur atteint 84 235 hl, contre 12 033 hl pour le lissage. Les contrats peuvent précéder les enlèvements de plusieurs mois.",
)
end(
    y,
    "Sources • Conseil de bassin du 30 novembre 2026, p. 1 et 2. DRAAF Occitanie, marché du vrac au 21 décembre. DGDDI.",
)

y = page(
    16,
    "15   /   Année civile",
    "Douze mois à cheval sur deux campagnes",
    "La projection de janvier à décembre 2027 commence six mois après la dernière observation et s’achève dix-sept mois après. Les cinq mois de fin 2026 restent des estimations tout au long du calcul.",
)
y = calgraph(y + 3, 100)
y = calendar_table(y)
y = ref(
    y - 5,
    "Volumes en hl, AOP et IGP de l’Aude et de l’Hérault. Le graphique représente le lissage additif. La reconduction répète les douze derniers mois connus, dans l’ordre saisonnier.",
)
y = block(
    y + 5,
    "Pourquoi retrouve-t-on 7,34 millions d’hl dans les deux calendriers ?",
    "Les sept premiers mois de 2027 sont communs aux deux calculs. Le lissage sans tendance répète ensuite le profil d’août à décembre 2026. Changer de calendrier laisse donc le total intact. La reconduction fait de même à 7,49 millions d’hl. Le SARIMA, lui, passe de 7,23 millions pour la campagne à 7,19 millions pour l’année.",
)
y = call(
    y,
    "La récolte 2027 reste inconnue",
    "Les scénarios de stocks des pages 13 et 14 s’arrêtent au 31 juillet 2027. Les prolonger jusqu’en décembre nécessiterait de nouvelles hypothèses sur les vendanges et les volumes disponibles à partir d’août.",
)
end(
    y,
    "Calculs • Séries consolidées des Douanes arrêtées à juillet 2026. Détail par mois dans outputs/mois_civils.csv.",
)

y = page(
    17,
    "16   /   Fiabilité",
    "Quatre années pour juger la prévision",
    "Pour prévoir 2022, chaque méthode utilise les données disponibles dans la série jusqu’en juillet 2021. Le calcul se répète un an plus tard, puis en 2023 et 2024. L’année 2026 n’est pas encore entièrement observable.",
)
rows = [["Modèle", "2027 en hl", "Erreur abs.¹", "WAPE", "Biais en hl"]]
for z in tests.itertuples():
    rows.append(
        [z.modele, fr(z.prevu_hl), fr(z.mae_hl), per(z.wape_pct), signe(z.biais_hl)]
    )
y = table(y, rows, [150, 90, 93, 76, M - 409], (1, 2, 3, 4), 9.9)
y = ref(
    y - 6,
    "¹ Erreur absolue moyenne en hl sur les années civiles 2022 à 2025. Le WAPE rapporte la somme des erreurs absolues à celle des volumes observés. Un biais positif indique une surestimation moyenne.",
)
y = block(
    y + 4,
    "Le choix de la méthode reste ouvert",
    "La moyenne sur trois ans obtient la plus faible erreur mais surestime les quatre années. Le lissage gagne 3 376 hl en moyenne sur la reconduction. Si on retire une année à la fois, la reconduction reprend l’avantage dans trois cas sur quatre.",
)
y = call(
    y,
    "De 6,38 à 7,77 millions d’hl pour le lissage, à titre indicatif",
    "Cette plage transpose les quantiles à 10 % et 90 % des erreurs sur 44 périodes glissantes, du sixième au dix-septième mois. Deux périodes voisines ont onze mois en commun. Seuls huit cas disposent de vingt erreurs antérieures pour tester la plage. Tous y entrent, sans garantie pour 2027.",
)
end(
    y,
    "Calculs • outputs/scores_calendrier.csv et outputs/influence_civile.csv. Origines mensuelles de juillet 2021 à février 2025.",
)

y = page(
    18,
    "17   /   Interprétation",
    "Peut-on annoncer une baisse en 2027 ?",
    "Le lissage donne 7,41 millions d’hl pour 2026 et 7,34 pour 2027. L’écart de 69 290 hl représente une baisse théorique de 0,94 %. L’incertitude sur les cinq derniers mois de 2026 suffit à en changer le signe.",
)
y = title(y, "Trois façons de compléter 2026 à prévision 2027 fixe")
rows = [["Hypothèse pour 2026", "Août à déc.", "Total 2026", "Écart 2027 / 2026"]]
for lab, key in [
    ("Taux du bassin", "transfert_hl"),
    ("Lissage additif", "lissage_hl"),
    ("Reconduction", "reconduction_hl"),
]:
    v = bassin.loc[2026, key]
    base = v + central.jan_juil_2026_hl
    rows.append([lab, fr(v), fr(base), pct(100 * (central.annee_2027_hl / base - 1))])
y = table(y, rows, [161, 106, 108, M - 375], (1, 2, 3), 10)
y = ref(
    y - 5,
    "Volumes en hl. Pour isoler l’effet de la base, seule la fin de 2026 varie. Chaque ligne conserve la prévision 2027 du lissage, soit 7 338 542 hl. Le taux du bassin sert uniquement à tester la sensibilité.",
)
y = call(
    y + 2,
    "Le seuil à surveiller pour août à décembre 2026 est de 2 415 426 hl",
    "En dessous de ce niveau, le même volume prévu pour 2027 correspond à une hausse. Au-dessus, il correspond à une baisse. Le seuil découle du volume prévu pour 2027, diminué des 4 923 116 hl déjà observés en 2026.",
)
y = block(
    y,
    "Sur les années passées, l’écart moyen dépasse cinq points",
    "Le lissage annonçait −1,53 % en 2023 alors que les sorties ont augmenté de 2,92 %. Sur les quatre années testées, l’écart absolu moyen entre les variations estimées et observées atteint 5,28 points. La direction du marché en 2027 reste incertaine.",
)
y = block(
    y,
    "À la prochaine publication des Douanes",
    "Il faudra confronter chaque estimation aux déclarations, vérifier les écarts par catégorie et conserver le calcul daté du 30 décembre. La réestimation intégrera uniquement les mois publiés. Les volumes restant à prévoir dépendront alors de la dernière date disponible.",
)
end(
    y,
    "Calculs • outputs/variations_civiles.csv. Les seuils de cette page portent sur la comparaison annuelle, pas sur les stocks.",
)

y = page(
    19,
    "18   /   Sources",
    "Retrouver les chiffres et les hypothèses",
    "Le registre permet de retrouver chacun des 21 fichiers des Douanes et d’en vérifier l’intégrité. Six tables rassemblent les données de conjoncture, les dénominations et les références utilisées.",
)
y = table(
    y,
    [
        ["Question", "Trace dans le projet"],
        [
            "Comment vérifier les cellules ?",
            "data/sources.csv et data/processed/controle_161a.csv",
        ],
        [
            "Quels codes sont retenus ?",
            "outputs/referentiel.csv et outputs/stock_codes.csv",
        ],
        ["Comment reproduire les tests ?", "models/protocole.md et src/robustesse.py"],
        [
            "Comment vérifier les scénarios ?",
            "outputs/pont.csv, outputs/grille.csv et src/economie.py",
        ],
        [
            "Quel calcul pour 2027 ?",
            "src/calendrier.py et outputs/perspectives_annuelles.csv",
        ],
        ["Comment explorer les résultats ?", "docs/index.html et powerbi/Vignes.pbip"],
    ],
    [194, M - 194],
    sz=10,
)
y = title(y, "Références cliquables")
for a in pd.read_csv("data/contexte/references.csv").itertuples():
    t(X, y, a.id, 9.3, "Bold", wine)
    t(X + 56, y, a.localisation, 9.35, "Bold", teal)
    c.linkURL(a.url, (X + 56, H - y - 3, R, H - y + 11), relative=0, thickness=0)
    y += 17
y = block(
    y + 13,
    "Prochaine validation",
    "Pour mesurer l’effet des révisions, il faudra conserver chaque déclaration telle qu’elle était à sa date de publication. Les prévisions pourront alors être comparées aux premiers chiffres publiés, puis aux volumes définitifs.",
)
end(
    y,
    "Guillaume Bousson • Étude indépendante, sans affiliation au CIVL. Les calculs et les interprétations engagent l’auteur.",
)


def methodes(depart):
    """Les mêmes pages complètent l’étude et forment un tiré à part autonome."""

    def eq(y, *expressions, sz=16):
        return formules(c, H, X, y - 5, M, *expressions, taille=sz)

    def ouvrir(k, sujet, titre, intro):
        return page(depart + k, f"Méthodes   /   {k:02d}   {sujet}", titre, intro)

    def terminer(y, source, libelle, lien):
        t(R, 798, libelle + "  ›", 8.6, "Bold", teal, "right")
        x = R - fm.stringWidth(libelle + "  ›", "Bold", 8.6)
        assert X + fm.stringWidth(source, "Sans", 8.35) < x - 9
        c.linkURL(lien, (x, H - 803, R, H - 786), relative=0, thickness=0)
        if depart:
            t(R - 76, 818, "Retour au protocole", 8.4, "Bold", teal, "right")
            c.linkRect(
                "",
                "page-8",
                (R - 160, H - 824, R - 72, H - 806),
                relative=0,
                thickness=0,
            )
        else:
            t(R - 76, 818, "Guillaume Bousson", 8.4, "Bold", teal, "right")
        end(y, source)

    paths = (
        lire("perspectives_mensuelles")
        .query("serie=='Total' and pas==1")
        .set_index("modele")
    )
    params = (
        lire("etats_lissage")
        .query("serie=='Total' and modele=='Lissage additif'")
        .sort_values("pas")
    )
    etat = params.iloc[0]

    def aout(nom):
        return fr(paths.loc[nom, "prevu_hl"]) + " hl"

    def an(nom):
        return fr(annual.loc[nom, "annee_2027_hl"]) + " hl"

    y = ouvrir(
        1,
        "Repères",
        "Comment prévoir les sorties de chais ?",
        "Combien de vin devrait quitter les chais de l’Aude et de l’Hérault en août 2026 ? Ce premier mois à estimer permet de suivre le calcul, des observations aux prévisions. Les exemples portent sur le total AOP et IGP.",
    )
    y = block(
        y,
        "Ce que le modèle connaît",
        "Le symbole y désigne le volume mensuel en hectolitres. T est le dernier mois observé. En juillet 2026, la série compte 120 mois depuis août 2016. Pour prévoir à l’horizon h, on utilise les observations disponibles jusqu’à T.",
    )
    y = title(y, "Deux façons de retrouver un mois comparable")
    y = eq(
        y,
        r"r(h)=1+((h-1)\ \mathrm{mod}\ 12),\qquad j=T-12+r(h)",
        r"\widehat{y}^{\,\mathrm{naif}}_{T+h\mid T}=y_j \qquad\qquad \widehat{y}^{\,\mathrm{moy}}_{T+h\mid T}=\frac{y_j+y_{j-12}+y_{j-24}}{3}",
    )
    y = (
        p(
            y,
            "La reconduction reprend août 2025. La moyenne donne le même poids aux trois derniers mois d’août. Au pas 13, août 2025 reste le dernier mois d’août observé.",
        )
        + 13
    )
    y = table(
        y,
        [
            [
                "Août 2023",
                "Août 2024",
                "Août 2025",
                "Reconduction",
                "Moyenne sur 3 ans",
            ],
            [
                "702 922 hl",
                "489 359 hl",
                "510 944 hl",
                aout(naif),
                aout("Moyenne sur 3 ans"),
            ],
        ],
        [91, 91, 91, 111, M - 384],
        (1, 2, 3, 4),
        9.9,
    )
    y = title(y, "Une trajectoire mensuelle, trois cumuls")
    y = eq(y, r"\widehat{Q}_{T}(a,b)=\sum_{h=a}^{b}\widehat{y}_{T+h\mid T}")
    y = table(
        y,
        [
            ["Question", "Pas", "Période", "Lissage additif"],
            [
                "Fin de 2026",
                "1 à 5",
                "Août à décembre 2026",
                fr(central.fin_2026_hl) + " hl",
            ],
            [
                "Campagne",
                "1 à 12",
                "Août 2026 à juillet 2027",
                fr(central.campagne_hl) + " hl",
            ],
            ["Année civile", "6 à 17", "Janvier à décembre 2027", an(lis)],
        ],
        [105, 67, 181, M - 353],
        (3,),
        10,
    )
    y = ref(
        y - 4,
        "Les sept premiers mois de 2027 entrent dans les deux derniers cumuls. Les cinq mois de fin 2026 restent estimés. Les volumes observés proviennent des états 161 A des Douanes.",
    )
    terminer(
        y,
        "Calculs • src/validation_temporelle.py et src/calendrier.py.",
        "Hyndman et Athanasopoulos · méthodes de référence",
        "https://otexts.com/fpp3/simple-methods.html",
    )

    y = ouvrir(
        2,
        "Lissage",
        "D’où viennent les 530 501 hl d’août ?",
        "Le lissage saisonnier additif sépare le niveau récent des sorties et l’effet propre à chaque mois. J’ai retenu une forme sans tendance.",
    )
    y = title(y, "Actualiser le niveau et l’effet du mois")
    y = eq(
        y,
        r"\ell_t=\alpha\,(y_t-s_{t-12})+(1-\alpha)\,\ell_{t-1}",
        r"s_t=\gamma\,(y_t-\ell_{t-1})+(1-\gamma)\,s_{t-12}",
        r"\widehat{y}_{T+h\mid T}=\ell_T+s_{T-12+r(h)}",
    )
    y = (
        p(
            y,
            "Le niveau évolue avec les volumes désaisonnalisés. L’effet du mois utilise le niveau précédent. À chaque départ, le programme estime les états initiaux et les poids en minimisant la somme des carrés des erreurs à un pas.",
        )
        + 14
    )
    y = table(
        y,
        [
            ["Paramètre estimé", "Valeur", "Interprétation sur la série totale"],
            [
                "Poids du niveau α",
                fr(etat.alpha, 4),
                "Le dernier mois désaisonnalisé pèse 22,8 % dans la mise à jour du niveau.",
            ],
            [
                "Poids saisonnier γ",
                fr(etat.gamma, 4),
                "Le profil saisonnier estimé reste fixe au cours de cet ajustement.",
            ],
        ],
        [131, 69, M - 200],
        (1,),
        10.3,
    )
    y = title(y, "Le calcul pour août 2026")

    def nombre_tex(v):
        return fr(v, 2).replace(",", "{,}").replace(" ", r"\,").replace("−", "-")

    y = eq(
        y,
        r"\widehat{y}_{\mathrm{ao\hat{u}t}\ 2026\mid T}="
        + nombre_tex(etat.niveau_hl)
        + ("+" if etat.saison_hl >= 0 else "")
        + nombre_tex(etat.saison_hl)
        + "="
        + nombre_tex(etat.prevision_hl)
        + r"\ \mathrm{hl}",
    )
    y = (
        p(
            y,
            "L’effet d’août retranche environ 76 658 hl au dernier niveau. Un poids γ nul ne supprime donc pas la saisonnalité. En l’absence de tendance, le profil se répète après douze mois. Les totaux de campagne et d’année civile sont donc égaux.",
        )
        + 16
    )
    y = title(y, "Faut-il séparer les AOP et les IGP ?")
    y = eq(
        y,
        r"\widehat{y}^{\,\mathrm{somme}}_{T+h\mid T}=\widehat{y}^{\,\mathrm{AOP}}_{T+h\mid T}+\widehat{y}^{\,\mathrm{IGP}}_{T+h\mid T}",
    )
    y = ref(
        y - 4,
        "La somme des deux lissages atteint 7 339 196 hl en 2027, contre 7 338 542 hl pour le lissage direct. Chaque série possède ses propres poids. L’écart de 654 hl est calculé avant arrondi.",
    )
    terminer(
        y,
        "Calculs • src/previsions.py et outputs/etats_lissage.csv.",
        "statsmodels · mise à jour des états",
        "https://www.statsmodels.org/stable/_modules/statsmodels/tsa/holtwinters/model.html",
    )

    y = ouvrir(
        3,
        "Robustesse",
        "Quelle trace laisse le pic de 2020 ?",
        "En juin et juillet 2020, les sorties dépassent de 825 940 hl la référence des trois années précédentes. Deux variantes du lissage permettent de mesurer le poids de cet épisode dans la prévision.",
    )
    y = title(y, "Remplacer les deux mois dans la série d’apprentissage")
    y = eq(
        y,
        r"\widetilde{y}_t=\frac{1}{3}\sum_{k=1}^{3}y_{t-12k}\qquad (t\in\{\mathrm{juin,\ juillet\ 2020}\})",
    )
    y = (
        p(
            y,
            "Juin et juillet sont traités séparément. Les valeurs de 2017, 2018 et 2019 servent de référence. Les erreurs sont toujours calculées sur les volumes observés.",
        )
        + 14
    )
    y = title(y, "Détecter aussi les autres valeurs atypiques")
    y = eq(
        y,
        r"y_t=\tau_t+s_t+u_t,\qquad m=\mathrm{m\acute{e}diane}(u_t)",
        r"d=3{,}5\times1{,}4826\times\mathrm{m\acute{e}diane}\left(|u_t-m|\right)",
        r"\widetilde{y}_t=y_t-u_t+\min\left(m+d,\max(m-d,u_t)\right)",
    )
    y = (
        p(
            y,
            "À chaque date, la décomposition STL robuste de période 12 isole tendance, saisonnalité et résidu. Seule la partie du résidu qui dépasse les bornes est retirée. Le lissage est ensuite réestimé. Le multiplicateur 3,5 est un choix de sensibilité.",
        )
        + 15
    )
    pic = lire("choc_2020").query("serie=='Total'").sort_values("date")
    rows = [["Série utilisée", "Juin 2020", "Juillet 2020", "Prévision 2027"]]
    for lib, k, model in [
        ("Observations", "brut_hl", lis),
        ("Deux mois remplacés", "moyenne3_hl", "Lissage sans pic"),
        ("Résidus bornés", "robuste_hl", "Lissage robuste"),
    ]:
        rows.append([lib, *[fr(z) + " hl" for z in pic[k]], an(model)])
    y = table(y, rows, [159, 106, 108, M - 373], (1, 2, 3), 10)
    y = call(
        y,
        "L’effet sur la prévision dépend du traitement",
        "Le remplacement ciblé relève la projection de 130 886 hl, contre 36 892 hl pour la règle générale. Ce test mesure l’influence des observations. Il ne permet pas de dire quelle part du pic vient de la distillation de crise.",
    )
    terminer(
        y,
        "Calculs • src/validation_temporelle.py et outputs/choc_2020.csv.",
        "statsmodels · décomposition STL",
        "https://www.statsmodels.org/stable/generated/statsmodels.tsa.seasonal.STL.html",
    )
    y = ouvrir(
        4,
        "SARIMA",
        "Comment un choc se propage-t-il ?",
        "Le modèle SARIMA relie les variations récentes aux erreurs des mois passés. La seconde spécification isole, en plus, un effet temporaire commun à juin et juillet 2020.",
    )
    y = title(y, "Deux différences et deux termes de moyenne mobile")
    y = eq(
        y,
        r"w_t=y_t-\delta D_t,\qquad B w_t=w_{t-1}",
        r"(1-B)(1-B^{12})\,w_t=(1+\theta B)(1+\Theta B^{12})\,\varepsilon_t",
    )
    y = (
        p(
            y,
            "Le SARIMA (0, 1, 1) × (0, 1, 1) de période 12, sans constante, compare la variation mensuelle à celle d’un an plus tôt. À droite, les erreurs de prévision à un pas aux retards 1, 12 et 13 ont pour coefficients θ, Θ et leur produit.",
        )
        + 15
    )
    y = title(y, "Pourquoi ajouter une indicatrice ?")
    y = (
        p(
            y,
            "D vaut 1 en juin et juillet 2020 et 0 ailleurs, y compris dans le futur. Le coefficient δ est soit fixé à zéro, soit estimé avec les autres paramètres. La différenciation porte sur la série corrigée de cet effet.",
        )
        + 14
    )
    r = lire("coefficients_sarima").query("serie=='Total'")
    rows = [["Spécification", "θ", "Θ", "Effet δ par mois", "Prévision 2027"]]
    for z in r.itertuples():
        rows.append(
            [
                "Avec intervention"
                if pd.notna(z.intervention_hl)
                else "Sans intervention",
                fr(z.theta, 4),
                fr(z.theta_saisonnier, 4),
                fr(z.intervention_hl) + " hl"
                if pd.notna(z.intervention_hl)
                else "0 hl fixé",
                an(z.modele),
            ]
        )
    y = table(y, rows, [130, 64, 69, 117, M - 380], (1, 2, 3, 4), 9.9)
    y = ref(
        y - 6,
        "Estimation par maximum de vraisemblance en espace d’état. Les volumes sont divisés par 100 000 avant ajustement puis reconvertis en hl, comme pour le lissage. Les signes suivent la convention de statsmodels.",
    )
    y = call(
        y + 4,
        "Comment interpréter les 363 003 hl ?",
        "Il s’agit d’un effet mensuel estimé, contraint à être identique sur les deux mois. Il dépend des hypothèses du modèle. La quantité réellement distillée ne peut pas être déduite de ce coefficient.",
    )
    y = block(
        y,
        "Une réserve sur la stabilité",
        "Le coefficient saisonnier est proche de −1 dans les deux cas, près de la limite d’inversibilité. Sur les quatre années civiles vérifiables, les deux variantes dépassent 800 000 hl d’erreur absolue moyenne. Je les conserve pour la comparaison.",
    )
    terminer(
        y,
        "Calculs • src/validation_temporelle.py et outputs/coefficients_sarima.csv.",
        "statsmodels · SARIMAX",
        "https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html",
    )

    y = ouvrir(
        5,
        "Ridge",
        "Quels indices donnent les derniers mois ?",
        "La régression Ridge combine les derniers volumes et le calendrier. Comme les retards et les moyennes se recoupent, la pénalisation limite l’amplitude des coefficients estimés.",
    )
    y = title(y, "Onze variables connues avant le mois à prévoir")
    y = eq(
        y,
        r"\bar{y}_{t,k}=\frac{1}{k}\sum_{j=1}^{k} y_{t-j},\qquad \omega_t=\frac{2\pi t}{12}",
        r"x_t=\left(y_{t-1},y_{t-2},y_{t-12},\bar{y}_{t,3},\bar{y}_{t,12},(\sin(k\omega_t),\cos(k\omega_t))_{k=1}^{3}\right)",
        sz=15.4,
    )
    y = (
        p(
            y,
            "Le compteur t commence à zéro en août 2016. Les cycles durent 12, 6 et 4 mois. Le retard annuel laisse 108 lignes d’apprentissage sur les 120 observations.",
        )
        + 15
    )
    y = title(y, "Réduire le poids des coefficients instables")
    y = eq(
        y,
        r"z_{tj}=\frac{x_{tj}-\mu_j}{\sigma_j},\qquad\widehat{y}_t=\widehat{b}+\sum_{j=1}^{11}\widehat{\beta}_j z_{tj}",
        r"\min_{b,\,\beta}\ \sum_{t=12}^{T}\left(y_t-b-\beta^\top z_t\right)^2+10\sum_{j=1}^{11}\beta_j^2",
        sz=15.3,
    )
    y = (
        p(
            y,
            "Les moyennes et écarts types sont calculés sur l’apprentissage seul. La constante b reste libre. J’ai fixé la pénalité à 10 pour tous les départs. La somme des carrés n’est pas divisée par le nombre de mois.",
        )
        + 16
    )
    decomp = lire("detail_ridge").query("serie=='Total' and pas==1")
    vals = decomp.groupby("famille").contribution_hl.sum()
    y = table(
        y,
        [
            [
                "Août 2026",
                "Constante",
                "Retards",
                "Moyennes",
                "Harmoniques",
                "Prévision",
            ],
            [
                "En hl",
                fr(decomp.constante_hl.iloc[0]),
                *[signe(vals[k]) for k in ("Retards", "Moyennes", "Harmoniques")],
                fr(decomp.prevision_hl.iloc[0]),
            ],
        ],
        [78, 80, 74, 85, 101, M - 418],
        (1, 2, 3, 4, 5),
        9.6,
    )
    y = ref(
        y - 5,
        "Ces contributions dépendent de la standardisation. Elles expliquent la somme calculée par le modèle, sans indiquer d’effet causal.",
    )
    y = call(
        y + 1,
        "Comment passer d’août à septembre ?",
        "Les 575 199 hl prévus pour août remplacent la valeur encore inconnue dans le retard d’un mois et les moyennes de septembre. Le calcul se poursuit jusqu’au pas 17 avec les mêmes coefficients et la même standardisation.",
    )
    terminer(
        y,
        "Calculs • src/previsions.py et outputs/detail_ridge.csv.",
        "scikit-learn · régression Ridge",
        "https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html",
    )

    y = ouvrir(
        6,
        "Validation",
        "Comment départager les prévisions ?",
        "Je réestime les modèles en avançant d’un mois à la fois, à partir de cinq ans d’historique. Une prévision entre dans le bilan une fois tous les mois de sa période observés. Les quatre années ci-dessous commencent six mois après la dernière observation.",
    )
    y = title(y, "Mesurer les erreurs sur le volume cumulé")
    y = eq(
        y,
        r"e_i=\widehat{Q}_i-Q_i,\qquad \mathrm{Biais}=\frac{1}{n}\sum_i e_i,\qquad \mathrm{MAE}=\frac{1}{n}\sum_i |e_i|",
        r"\mathrm{WAPE}=100\,\frac{\sum_i|e_i|}{\sum_i Q_i},\qquad \mathrm{RMSE}=\sqrt{\frac{1}{n}\sum_i e_i^2}",
        sz=15.3,
    )
    y = ref(
        y - 4,
        "Pour les n dates de départ, une erreur positive indique une surestimation. La MAE mesure l’erreur absolue moyenne en hl. Le WAPE rapporte la somme des erreurs absolues au volume total observé. La RMSE donne plus de poids aux grandes erreurs.",
    )
    rows = [["Fin d’historique", "Cible", "Lissage", "Observé", "Erreur en hl"]]
    for z in hist.itertuples():
        rows.append(
            [
                "Juillet " + z.origine[:4],
                z.fin[:4],
                fr(z.prevu_hl),
                fr(z.observe_hl),
                signe(z.erreur_hl),
            ]
        )
    y = table(y, rows, [125, 58, 109, 108, M - 400], (1, 2, 3, 4), 9.95)
    y = ref(
        y - 5,
        "Sur ces quatre années, la MAE du lissage atteint 628 238 hl, son biais +305 741 hl et son WAPE 7,74 %. La reconduction donne une MAE de 631 614 hl. Les deux méthodes restent proches au regard de ces erreurs.",
    )
    y = title(y + 5, "D’où vient la plage de 6,38 à 7,77 millions d’hl ?")
    y = eq(
        y,
        r"I_T=\left[\widehat{Q}_T-q_{0{,}90}(e),\quad\widehat{Q}_T-q_{0{,}10}(e)\right]",
    )
    y = (
        p(
            y,
            "Je soustrais les quantiles à 90 % et à 10 % des erreurs signées sur les pas 6 à 17. Je demande au moins vingt erreurs connues. Comme seuls quatre départs de juillet sont évaluables, j’utilise les 44 départs mensuels. Leurs périodes cibles se chevauchent.",
        )
        + 11
    )
    y = ref(
        y,
        "La plage donne un ordre de grandeur pour 2027. Seules huit fenêtres ont assez d’antécédents pour tester sa couverture. Les révisions des déclarations et leurs dates de disponibilité ne sont pas reconstituées.",
    )
    terminer(
        y,
        "Calculs • src/calendrier.py et notebooks/05_Modeles.ipynb.",
        "Hyndman et Athanasopoulos · validation chronologique",
        "https://otexts.com/fpp3/tscv.html",
    )


methodes(19)
c.save()
total = 6
c = canvas.Canvas("reports/methodes-prevision.pdf", pagesize=A4)
c.setTitle(
    "Prévoir les sorties de chais • Équations et applications dans l’Aude et l’Hérault"
)
c.setAuthor("Guillaume Bousson")
methodes(0)
c.save()

total = 2
c = canvas.Canvas("reports/note-economique.pdf", pagesize=A4)
c.setTitle("Sorties de chais et récolte 2026 • Note de conjoncture")
c.setAuthor("Guillaume Bousson")
y = page(
    1,
    "Note économique   /   30 décembre 2026",
    "Récolte en hausse, débouchés contrastés",
    "Au 31 juillet 2026, les producteurs de l’Aude et de l’Hérault détenaient 20 % de vin AOP et IGP de moins qu’un an plus tôt. La DRAAF estime que la récolte du bassin rebondirait de 25 %. Les stocks vont-ils se reconstituer ?",
)
y = call(
    y,
    "Les trois derniers bilans suggèrent une remontée des stocks",
    "Si les sorties restent stables, le stock passerait de 3,20 millions d’hl à un niveau compris entre 3,93 et 4,28 millions. Ce calcul suppose une composition médiane de la récolte et reprend les écarts comptables des trois derniers bilans. Une partie des vins en stock peut déjà être vendue.",
)
y = block(
    y + 5,
    "Un recul des sorties concentré dans l’Aude",
    "En 2025-2026, 7 488 948 hl sont sortis des chais des deux départements (−2,04 %). Les volumes ont diminué de 5,69 % en AOP et de 1,29 % en IGP. Les IGP de l’Aude représentent à elles seules 75 % du recul net. Ces chiffres couvrent plusieurs interprofessions.",
)
liens = pd.read_csv("data/contexte/references.csv").set_index("id").url
for cle, xx, texte in [
    ("REC", X, "Estimation de récolte"),
    ("VRA", X + 155, "Contrats et prix du vrac"),
    ("DGD", X + 324, "États mensuels des Douanes"),
]:
    t(xx, 738, texte + "  ›", 9.6, "Bold", teal)
    c.linkURL(liens.loc[cle], (xx, H - 743, xx + 147, H - 725), relative=0, thickness=0)
assert y < 623
y = title(y, "Le vrac IGP au début de la campagne 2026-2027")
y = marche(y)
y = ref(
    y - 6,
    "Ancien Languedoc-Roussillon. Variations sur un an des contrats cumulés à la semaine 17 et des prix de novembre. La part de l’IGP Oc dans les contrats ne mesure pas son poids dans les sorties. S17 désigne la 17e semaine de campagne.",
)
y = block(
    y,
    "Deux questions à poser aux opérateurs",
    "À Faugères, les stocks des trois codes suivis reculent de 10,71 %, surtout en rouge. Quel volume reste libre après déduction des contrats en cours ? En Vallée du Paradis, le rosé explique la hausse de 6,94 % des trois codes réunis. Quelle part attend déjà son enlèvement ?",
)
end(
    y,
    "Guillaume Bousson • Étude indépendante. Sources DGDDI, inventaires au 31 juillet et DRAAF Occitanie, novembre et décembre.",
)
y = page(
    2,
    "Note économique   /   Perspectives",
    "Quel volume attendre en 2027 ?",
    "Le lissage saisonnier donne 7,34 millions d’hl de sorties en 2027, contre 7,49 millions si chaque mois retrouve son dernier volume connu. L’écart entre ces deux repères reste modeste face aux erreurs passées.",
)
y = calgraph(y + 1, 102)
y = ref(
    y - 6,
    "Aude et Hérault, vins AOP et IGP. Le graphique suit le lissage additif. Les cinq mois d’août à décembre 2026 sont estimés. Les douze mois de 2027 sont prévus à partir de la série arrêtée à juillet 2026.",
)
y = block(
    y + 5,
    "Les premières indications de l’automne",
    "Les sorties commercialisables AOC et IGP du bassin ont reculé de 6,72 % sur douze mois à fin septembre. Appliquer ce taux aux deux départements donnerait 2,39 millions d’hl d’août à décembre, contre 2,48 millions avec le lissage. Sur trois fins d’année, cette transposition se révèle moins précise en moyenne.",
)
y = call(
    y,
    "Une baisse de 0,94 % en 2027 reste trop incertaine pour être annoncée",
    "Le lissage estime 2026 à 7,41 millions d’hl. Si les sorties d’août à décembre sont inférieures à 2 415 426 hl, les 7,34 millions prévus pour 2027 correspondraient à une hausse. Sur les quatre années vérifiables, l’erreur absolue moyenne du lissage atteint 628 238 hl.",
)
y = block(
    y,
    "Le stock se mesure à la fin de la campagne, en juillet",
    "Pour stabiliser le stock, il faudrait 8,30 millions d’hl de sorties d’août 2026 à juillet 2027 sous les hypothèses médianes de production et d’écart comptable. Le lissage donne 7,34 millions sur cette période aussi, car il reproduit le même profil chaque année. La récolte 2027 reste inconnue.",
)
end(
    y,
    "Guillaume Bousson • DGDDI, DRAAF Occitanie et conseil de bassin du 30 novembre 2026. Détail dans l’étude, pages 13 à 19.",
)
c.save()
