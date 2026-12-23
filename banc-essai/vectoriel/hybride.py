"""Recherche hybride : faite par la base, ou refaite dans l'agent (textes rechargés, BM25 en mémoire, fusion).

  uv run python banc-essai/vectoriel/hybride.py classer <moteur>     # base déjà remplie du corpus réel
  uv run python banc-essai/vectoriel/hybride.py agent <moteur> <reel|x10>   # coût de la version « agent »
  uv run --group modeles python banc-essai/vectoriel/hybride.py noter       # qualité, avant et après reclassement
  uv run --group modeles python banc-essai/vectoriel/hybride.py reclassement   # durée du reclassement seul
"""

import json
import sys
import time

import numpy as np
from rank_bm25 import BM25Okapi

from commun import DONNEES, K, centiles, charge, charger, ecrire, exact, jetons, rrf

CLASSEMENTS = DONNEES / "classements"
RECLASSEUR = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # celui de l'agent


def rss_mo():
    return int(next(l for l in open("/proc/self/status") if l.startswith("VmRSS")).split()[1]) / 1024


def bm25(index, ids, question, k=K):
    s = index.get_scores(jetons(question))
    return [ids[i] for i in np.argsort(-s, kind="stable")[:k] if s[i] > 0]


def classer(nom):
    from moteurs import MOTEURS

    L, V, Q, Vq = charger("reel")
    m = MOTEURS[nom]()
    m.connecter()
    ids, docs = m.tous_les_textes()
    index = BM25Okapi([jetons(d) for d in docs])
    dense = [m.chercher(v.tolist(), K) for v in Vq]
    lex = [bm25(index, ids, q["question"]) for q in Q]
    C = {f"{nom} | vecteurs seuls": dense,
         f"{nom} | hybride refait dans l'agent": [rrf(d, l) for d, l in zip(dense, lex)]}
    if m.hybride_natif:
        C[f"{nom} | mots seuls, par la base"] = [m.mots(q["question"], K) for q in Q]
        C[f"{nom} | hybride fait par la base"] = [m.hybride(v.tolist(), q["question"], K) for v, q in zip(Vq, Q)]
    if nom == "pgvector":  # autre formule de rang de PostgreSQL, pour ne pas juger sur une seule
        m.RANG = "ts_rank(mots, q, 1)"
        C[f"{nom} | hybride fait par la base (ts_rank)"] = [m.hybride(v.tolist(), q["question"], K) for v, q in zip(Vq, Q)]
    CLASSEMENTS.mkdir(parents=True, exist_ok=True)
    (CLASSEMENTS / f"{nom}.json").write_text(json.dumps(C))
    print(nom, len(C), "classements")


def agent(nom, volume):
    """Ce que l'agent paie à côté de la base : relire tous les textes, tokeniser, garder l'index, relire par identifiants."""
    from moteurs import MOTEURS

    Q = json.loads((DONNEES / "questions.json").read_text())
    Vq = np.load(DONNEES / "questions.npy")
    m = MOTEURS[nom]()
    m.connecter()
    m.chercher(Vq[0].tolist(), K)
    avant, t = rss_mo(), time.perf_counter()
    ids, docs = m.tous_les_textes()
    lecture = time.perf_counter() - t
    index = BM25Okapi([jetons(d) for d in docs])
    total = time.perf_counter() - t
    del docs
    ms = []
    for _ in range(4 if volume == "reel" else 2):
        for v, q in zip(Vq, Q):
            t = time.perf_counter()
            d = m.chercher(v.tolist(), K)
            m.compter()  # l'agent compare le compte à chaque question pour savoir si son index est périmé
            l = bm25(index, ids, q["question"])
            m.par_ids(l) if l else None
            rrf(d, l)
            ms.append((time.perf_counter() - t) * 1000)
    ecrire("hybride-agent", nom, volume, {
        "passages": len(ids), "lecture_des_textes_s": round(lecture, 1), "construction_totale_s": round(total, 1),
        "memoire_ajoutee_a_l_agent_mo": round(rss_mo() - avant), **centiles(ms[len(Q):]), "charge": charge()})


def noter():
    import torch
    from sentence_transformers import CrossEncoder

    torch.set_num_threads(4)
    L, V, Q, Vq = charger("reel")
    par = {l["id"]: l for l in L}
    ids = np.array([l["id"] for l in L])
    ids_l, index = ids.tolist(), BM25Okapi([jetons(l["doc"]) for l in L])
    dense = [ids[exact(V, q)].tolist() for q in Vq]
    lex = [bm25(index, ids_l, q["question"]) for q in Q]
    C = {"référence | vecteurs seuls (calcul exact)": dense, "référence | mots seuls (BM25 de l'agent)": lex,
         "référence | hybride de l'agent (calcul exact)": [rrf(d, l) for d, l in zip(dense, lex)]}
    for f in sorted(CLASSEMENTS.glob("*.json")):
        C |= json.loads(f.read_text())
    modele = CrossEncoder(RECLASSEUR, device="cpu")
    memo = {}
    for n, q in enumerate(Q):
        x = sorted({i for c in C.values() for i in c[n]})
        if x:
            textes = [(p["meta"].get("section_path") or "") and p["meta"]["section_path"] + "\n\n" + p["doc"] or p["doc"]
                      for p in (par[i] for i in x)]
            memo |= {(n, i): float(s) for i, s in zip(x, modele.predict([[q["question"], t] for t in textes], batch_size=32, show_progress_bar=False))}
        if n % 30 == 0:
            print(n, "questions reclassées", flush=True)

    def rangs(c, reclasser):
        out = []
        for n, q in enumerate(Q):
            liste, vus = sorted(c[n], key=lambda i: -memo[n, i]) if reclasser else c[n], []
            for i in liste:
                e = par[i]["meta"]["element_id"]
                if e not in vus:
                    vus.append(e)
            out.append(next((r for r, e in enumerate(vus, 1) if e in q["gold"]), 999))
        return out

    def bilan(r):
        return {"premier": sum(x == 1 for x in r), "top3": sum(x <= 3 for x in r), "top10": sum(x <= 10 for x in r),
                "top50": sum(x <= 50 for x in r), "mrr": round(float(np.mean([1 / x if x < 999 else 0 for x in r])), 3)}

    R, ref = {}, {f: rangs(C["référence | hybride de l'agent (calcul exact)"], f) for f in (False, True)}
    for nom, c in C.items():
        R[nom] = {}
        for f, etiquette in ((False, "avant"), (True, "apres_reclassement")):
            r = rangs(c, f)
            R[nom][etiquette] = {**bilan(r), "top10_gagnees": sum(x <= 10 < y for x, y in zip(r, ref[f])),
                                 "top10_perdues": sum(y <= 10 < x for x, y in zip(r, ref[f]))}
        print(f"{nom:58s}", R[nom], flush=True)
    ecrire("qualite", "tous", "reel", {"questions": len(Q), "classements": R})


def reclassement():
    """L'étape suivante de la chaîne, pour situer les latences : reclasser 50 passages, sur processeur."""
    import torch
    from sentence_transformers import CrossEncoder

    torch.set_num_threads(4)
    L = json.loads((DONNEES / "reel.json").read_text())
    par = {l["id"]: l["doc"] for l in L}
    Q = json.loads((DONNEES / "questions.json").read_text())
    C = json.loads((CLASSEMENTS / "qdrant.json").read_text())["qdrant | hybride fait par la base"]
    modele, ms = CrossEncoder(RECLASSEUR, device="cpu"), []
    for q, c in list(zip(Q, C))[:31]:
        t = time.perf_counter()
        modele.predict([[q["question"], par[i]] for i in c], batch_size=32, show_progress_bar=False)
        ms.append((time.perf_counter() - t) * 1000)
    ecrire("reclassement", "processeur-4-fils", "reel", {**centiles(ms[1:]), "charge": charge()})


{"classer": classer, "agent": agent, "noter": noter, "reclassement": reclassement}[sys.argv[1]](*sys.argv[2:])
