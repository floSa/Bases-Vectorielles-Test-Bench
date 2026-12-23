"""Corpus, vérité exacte, fusion et écriture des résultats."""

from __future__ import annotations

import datetime
import json
import os
import re
import unicodedata
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
DONNEES = Path(os.environ.get("BANC_DONNEES", RACINE / "donnees"))
# un essai sur d'autres données (corpus fictif) garde ses résultats avec elles
RESULTATS = DONNEES / "resultats" if "BANC_DONNEES" in os.environ else RACINE / "banc-essai" / "resultats" / "vectoriel"
K = 50  # candidats demandés par l'agent (FETCH_K)


def charger(volume: str):
    """volume : « reel » ou « x10 ». Rend (lignes, matrice, questions, vecteurs des questions)."""
    lignes = json.loads((DONNEES / f"{volume}.json").read_text())
    V = np.load(DONNEES / f"{volume}.npy")
    for l, v in zip(lignes, V):
        l["vec"] = v.tolist()
    return lignes, V, json.loads((DONNEES / "questions.json").read_text()), np.load(DONNEES / "questions.npy")


def exact(V, q, k=K, masque=None):
    """Les k plus proches, calculés sur tous les vecteurs."""
    d = ((V - q) ** 2).sum(1)
    if masque is not None:
        d = np.where(masque, d, np.inf)
        k = min(k, int(masque.sum()))
    return np.argsort(d, kind="stable")[:k]


def rappel(trouves, attendus) -> float:
    return len(set(trouves) & set(attendus)) / max(1, len(attendus))


def jetons(texte: str) -> list[str]:
    """Le découpage en mots de l'agent : minuscules, sans accents, deux caractères au moins."""
    t = unicodedata.normalize("NFKD", texte.lower())
    return [m for m in re.findall(r"\w+", "".join(c for c in t if not unicodedata.combining(c))) if len(m) >= 2]


def rrf(*classements, k=K):
    s: dict[str, float] = {}
    for c in classements:
        for r, i in enumerate(c, 1):
            s[i] = s.get(i, 0) + 1 / (60 + r)
    return sorted(s, key=lambda i: -s[i])[:k]


def centiles(ms) -> dict:
    return {"mediane_ms": round(float(np.median(ms)), 2), "p95_ms": round(float(np.percentile(ms, 95)), 2), "n": len(ms)}


def charge() -> list[float]:
    return [round(x, 1) for x in os.getloadavg()]


def ecrire(etape: str, moteur: str, volume: str, donnees: dict) -> None:
    RESULTATS.mkdir(parents=True, exist_ok=True)
    f = RESULTATS / f"{etape}-{datetime.date.today()}-{moteur}-{volume}.json"
    f.write_text(json.dumps({"etape": etape, "moteur": moteur, "volume": volume,
                             "fin": datetime.datetime.now().isoformat(timespec="seconds"), **donnees},
                            ensure_ascii=False, indent=1) + "\n")
    print("->", f.name, flush=True)
