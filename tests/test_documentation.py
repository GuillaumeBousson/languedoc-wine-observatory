"""Contrôles des liens internes et des résultats publiés dans les carnets."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestDocumentation(unittest.TestCase):
    def test_liens(self):
        for dossier in ("", "models", "data", "powerbi", "outputs"):
            for page in (ROOT / dossier).glob("*.md"):
                for lien in re.findall(
                    r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")
                ):
                    if lien.startswith(("https://", "http://", "#")):
                        continue
                    with self.subTest(page=page.name, lien=lien):
                        cible = (page.parent / lien.split("#")[0]).resolve()
                        self.assertTrue(cible.is_relative_to(ROOT) and cible.exists())

    def test_publications_en_ligne(self):
        index = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertTrue((ROOT / "docs/.nojekyll").is_file())
        for nom in (
            "note-economique.pdf",
            "methodes-prevision.pdf",
            "etude-viticole.pdf",
        ):
            self.assertEqual(
                (ROOT / "docs" / nom).read_bytes(),
                (ROOT / "reports" / nom).read_bytes(),
            )
            self.assertIn(f'href="{nom}"', index)
        self.assertEqual(
            (ROOT / "docs/sorties-2027.png").read_bytes(),
            (ROOT / "reports/figures/sorties-2027.png").read_bytes(),
        )
        for vue in ("annee-2027", "fiabilite", "scenarios"):
            self.assertIn(f'"{vue}"', index)
            self.assertIn("/#" + vue, (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_carnets(self):
        carnets = list((ROOT / "notebooks").glob("*.ipynb"))
        self.assertEqual(len(carnets), 5)
        for chemin in carnets:
            contenu = json.loads(chemin.read_text(encoding="utf-8"))
            code = [c for c in contenu["cells"] if c["cell_type"] == "code"]
            with self.subTest(carnet=chemin.name):
                self.assertTrue(code)
                self.assertTrue(all(c["execution_count"] is not None for c in code))
                sorties = [v for c in code for v in c["outputs"]]
                self.assertFalse(any(v["output_type"] == "error" for v in sorties))
                self.assertTrue(any("image/png" in v.get("data", {}) for v in sorties))
