"""Prépare les données du banc dans donnees/ (jamais versionné).

  uv run --group modeles python banc-essai/vectoriel/preparer.py --passages a.json [b.json] --questions q.json
  uv run python banc-essai/vectoriel/preparer.py --fictif      # sans corpus ni modèle : vecteurs inventés

passages  : [{"id", "doc", "meta": {"source_path", "element_id", "collection", "language", "section_title", …}}]
questions : [{"question", "gold": [element_id, …]}]

Produit le volume « reel » (le corpus tel quel) et « x10 » (le corpus et neuf copies dérivées :
vecteur bruité, texte recomposé à partir de deux passages, documents et ouvrages renommés).
"""

import argparse
import json
from pathlib import Path

import numpy as np

from commun import DONNEES

MODELE = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # celui des deux projets

a = argparse.ArgumentParser()
a.add_argument("--passages", nargs="+", type=Path)
a.add_argument("--questions", type=Path)
a.add_argument("--fictif", action="store_true")
a = a.parse_args()
rng = np.random.default_rng(20261224)
DONNEES.mkdir(parents=True, exist_ok=True)

if a.fictif:
    mots = np.array([f"{x}{y}{z}" for x in ("bra", "col", "dru", "fel", "gri", "mon", "pal", "tur") for y in "aeiou"
                     for z in ("nde", "ris", "ton", "vel", "xi", "zar")])
    P = []
    for i in range(10_000):
        d = i // 160
        P.append({"id": f"{i:010x}", "doc": " ".join(rng.choice(mots, 50)), "meta": {
            "element_id": f"{i:010x}", "source_path": f"doc-{d}", "collection": f"ouvrage-{d % 7}",
            "language": "fr" if d % 16 == 0 else "en", "section_title": "", "section_path": "", "page_no": i % 160}})
    centres = rng.normal(0, .3, (200, 384))
    V = (centres[rng.integers(0, 200, len(P))] + rng.normal(0, .2, (len(P), 384))).astype("float32")
    cibles = rng.choice(len(P), 150, replace=False)
    Q = [{"question": " ".join(P[c]["doc"].split()[5:13]), "gold": [P[c]["id"]]} for c in cibles]
    Vq = (V[cibles] + rng.normal(0, .15, (150, 384))).astype("float32")
else:
    from sentence_transformers import SentenceTransformer

    P = [x for f in a.passages for x in json.loads(f.read_text())]
    presents = {p["meta"]["element_id"] for p in P}
    Q = [q for q in json.loads(a.questions.read_text()) if set(q["gold"]) & presents]
    m = SentenceTransformer(MODELE, device="cpu")
    # le vecteur porte le titre de section devant le texte ; le texte rangé reste brut
    V = m.encode([f"{p['meta']['section_title']}\n\n{p['doc']}" if p["meta"].get("section_title") else p["doc"]
                  for p in P], batch_size=64).astype("float32")
    Vq = m.encode([q["question"] for q in Q]).astype("float32")

assert len({p["id"] for p in P}) == len(P), "identifiants en double"
lignes, vecteurs = list(P), [V]
for n in range(1, 10):
    # bruit de moitié d'écart-type : cosinus d'environ 0,9 avec l'original
    vecteurs.append((V + rng.normal(0, .5 * V.std(), V.shape)).astype("float32"))
    x, y = rng.integers(0, len(P), (2, len(P)))
    for i, p in enumerate(P):
        d1, d2 = P[x[i]]["doc"], P[y[i]]["doc"]
        me = p["meta"]
        lignes.append({"id": f"{p['id']}~{n}", "doc": d1[: len(d1) // 2] + " " + d2[len(d2) // 2:], "meta": {
            **me, "element_id": f"{me['element_id']}~{n}", "source_path": f"{me['source_path']}~{n}",
            "collection": f"{me['collection']}~{n}"}})
for nom, l, v in (("reel", P, V), ("x10", lignes, np.concatenate(vecteurs))):
    (DONNEES / f"{nom}.json").write_text(json.dumps(l, ensure_ascii=False))
    np.save(DONNEES / f"{nom}.npy", v)
    print(nom, len(l), "passages", v.shape)
(DONNEES / "questions.json").write_text(json.dumps(Q, ensure_ascii=False))
np.save(DONNEES / "questions.npy", Vq)
cos = (V * vecteurs[1]).sum(1) / np.linalg.norm(V, axis=1) / np.linalg.norm(vecteurs[1], axis=1)
print(len(Q), "questions ; cosinus médian original / copie :", round(float(np.median(cos)), 3))
