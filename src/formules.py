"""Composer les équations comme des tracés vectoriels dans les deux PDF."""

from functools import lru_cache

from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextPath
from reportlab.lib.colors import HexColor


@lru_cache(maxsize=60)
def trace(tex, taille):
    font = FontProperties(math_fontfamily="stix")
    p = TextPath((0, 0), "$" + tex + "$", size=taille, prop=font, usetex=False)
    return p, p.get_extents()


def formules(canvas, hauteur, gauche, y, largeur, *expressions, taille=16):
    """Associer à chaque formule son code TeX lisible par les outils d’accessibilité."""
    items = [trace(tex, taille) for tex in expressions]
    hauteur_bloc = sum(box.height for _, box in items) + 18 + 9 * (len(items) - 1)
    canvas.saveState()
    canvas.setFillColor(HexColor("#F2F5F2"))
    canvas.rect(
        gauche, hauteur - y - hauteur_bloc, largeur, hauteur_bloc, stroke=0, fill=1
    )
    canvas.setFillColor(HexColor("#174F49"))
    canvas.rect(gauche, hauteur - y - hauteur_bloc, 2.1, hauteur_bloc, stroke=0, fill=1)
    ligne = y + 9
    for tex, (path, box) in zip(expressions, items):
        if box.width > largeur - 26:
            raise ValueError(f"Formule trop large ({box.width:.1f} pts) : {tex}")
        canvas.saveState()
        canvas.translate(
            gauche + (largeur - box.width) / 2 - box.xmin, hauteur - ligne - box.ymax
        )
        courbe = canvas.beginPath()
        # Les glyphes TrueType utilisent des courbes quadratiques.
        for points, code in path.iter_segments(curves=True, simplify=False):
            if code == Path.MOVETO:
                x, y0 = points
                courbe.moveTo(x, y0)
            elif code == Path.LINETO:
                x, y0 = points
                courbe.lineTo(x, y0)
            elif code == Path.CURVE3:
                u, v, x1, y1 = points
                courbe.curveTo(
                    (x + 2 * u) / 3,
                    (y0 + 2 * v) / 3,
                    (x1 + 2 * u) / 3,
                    (y1 + 2 * v) / 3,
                    x1,
                    y1,
                )
                x, y0 = x1, y1
            elif code == Path.CURVE4:
                courbe.curveTo(*points)
                x, y0 = points[-2:]
            elif code == Path.CLOSEPOLY:
                courbe.close()
        texte = ("$$" + tex + "$$").encode("utf-16-be").hex()
        canvas.addLiteral("/Span << /ActualText <FEFF" + texte + "> >> BDC")
        canvas.drawPath(courbe, stroke=0, fill=1, fillMode=1)
        canvas.addLiteral("EMC")
        canvas.restoreState()
        ligne += box.height + 9
    canvas.restoreState()
    return y + hauteur_bloc + 16
