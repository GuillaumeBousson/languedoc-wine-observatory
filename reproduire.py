"""Rejouer les calculs depuis le dossier local, sans connexion ni téléchargement de données."""

import csv
import hashlib
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def main():
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
        raise SystemExit("Exécuter sans optimisation pour conserver les contrôles.")
    for sub in ["data/processed", "outputs", "docs", "reports", "powerbi"]:
        (BASE / sub).mkdir(exist_ok=True, parents=True)
    env = dict(
        os.environ,
        PYTHONUTF8="1",
        PYTHONIOENCODING="utf-8",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
    )
    with (BASE / "data/sources.csv").open(encoding="utf-8") as f:
        manifest = list(csv.DictReader(f))
    assert len(manifest) == len({v["fichier"] for v in manifest}) == 21
    for v in manifest:
        p = BASE / "data/raw" / v["fichier"]
        if (
            not p.exists()
            or p.stat().st_size != int(v["octets"])
            or hashlib.sha256(p.read_bytes()).hexdigest() != v["sha256"]
        ):
            raise SystemExit(f"Source manquante ou modifiée : {p}")
    for row in csv.DictReader(
        (BASE / "data/contexte_manifest.csv").read_text(encoding="utf-8").splitlines()
    ):
        f = BASE / "data/contexte" / row["fichier"]
        if hashlib.sha256(f.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Contexte modifié {f}")
    for name in [
        "sorties",
        "production",
        "stocks",
        "previsions",
        "validation_temporelle",
        "calendrier",
        "parametres",
        "robustesse",
        "economie",
        "contre_verification",
        "analyse",
        "powerbi",
        "rapports",
        "figure",
        "site",
    ]:
        print(">>>", name, flush=True)
        subprocess.run(
            [sys.executable, "src/" + name + ".py"], cwd=BASE, env=env, check=True
        )
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-v", "-s", "tests"],
        cwd=BASE,
        env=env,
        check=True,
    )
    print(
        "Reproduction terminée. Ouvrir docs/index.html ou reports/note-economique.pdf."
    )


if __name__ == "__main__":
    main()
