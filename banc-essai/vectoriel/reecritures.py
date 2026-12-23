"""Suppressions et réécritures répétées : ce qui reste sur le disque, et ce que devient la recherche.

  uv run python banc-essai/vectoriel/reecritures.py <moteur> <collection|documents> [tours]

collection : on supprime la collection et on réécrit tout (réindexation complète).
documents  : on supprime puis réécrit chaque document (réingestion d'un fichier modifié).
"""

import sys
import time

import numpy as np

from commun import K, centiles, charge, charger, ecrire, exact, rappel
from moteurs import LOT, MOTEURS

nom, mode, tours = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5
L, V, Q, Vq = charger("reel")
ids = np.array([l["id"] for l in L])
vrais = [ids[exact(V, q, K)] for q in Vq]
docs = {}
for l in L:
    docs.setdefault(l["meta"]["source_path"], []).append(l)
m = MOTEURS[nom]()


def lots(x):
    for i in range(0, len(x), LOT):
        m.ecrire(x[i:i + LOT])


def releve(quoi, duree):
    m.finir()
    ms, r = [], []
    for q, v in zip(Vq, vrais):
        t = time.perf_counter()
        x = m.chercher(q.tolist(), K)
        ms.append((time.perf_counter() - t) * 1000)
        r.append(rappel(x, v))
    e = {"apres": quoi, "duree_s": round(duree, 1), "passages": m.compter(), "disque_mo": round(m.disque_mo()),
         "memoire_mo": round(m.memoire_mo()), "rappel_50": round(float(np.mean(r)), 4), **centiles(ms), "charge": charge()}
    if hasattr(m, "table_mo"):
        e["table_et_index_mo"] = round(m.table_mo())
    if hasattr(m, "lignes_mortes"):
        e["lignes_mortes"] = m.lignes_mortes()
    print(e, flush=True)
    return e


m.demarrer(neuf=True)
m.creer()
t = time.perf_counter()
lots(L)
E = [releve("première écriture", time.perf_counter() - t)]
for n in range(1, tours + 1):
    t = time.perf_counter()
    if mode == "collection":
        m.vider()
        m.creer()
        lots(L)
    else:
        for sp, x in docs.items():
            m.supprimer_document(sp)
            lots(x)
    E.append(releve(f"tour {n}", time.perf_counter() - t))
t = time.perf_counter()
texte = m.entretien()
E.append({**releve("entretien", time.perf_counter() - t), "commande": texte})
ecrire(f"reecritures-{mode}", nom, "reel", {"tours": tours, "releves": E})
