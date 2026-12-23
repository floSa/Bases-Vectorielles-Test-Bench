"""Coupure brutale (SIGKILL) pendant une écriture : que reste-t-il de ce que la base avait confirmé ?

  uv run python banc-essai/vectoriel/coupure.py <moteur>

Tue le processus, pas la machine : le cache de fichiers du système survit. Une coupure de courant n'est pas testée.
"""

import sys
import threading
import time

import numpy as np

from commun import K, charge, charger, ecrire, exact, rappel
from moteurs import LOT, MOTEURS, docker

nom = sys.argv[1]
L, V, Q, Vq = charger("x10")
ids = np.array([l["id"] for l in L])
rang = {i: n for n, i in enumerate(ids)}
essais = []


def interroger(m, presents):
    """Rappel moyen des recherches qui aboutissent, et nombre de recherches refusées par la base."""
    la = np.sort([rang[i] for i in presents])  # calcul exact sur les seuls passages présents
    r, refus, message = [], 0, None
    for q in Vq:
        try:
            r.append(rappel(m.chercher(q.tolist(), K), ids[la][exact(V[la], q, K)]))
        except Exception as e:
            refus, message = refus + 1, str(e)[:120]
    return {"rappel_50": round(float(np.mean(r)), 4) if r else None, "recherches_en_erreur": refus, "message": message}


for duree in (3, 6, 10):
    m = MOTEURS[nom]()
    m.demarrer(neuf=True)
    m.creer()
    confirmes = 0
    minuterie = threading.Timer(duree, lambda: docker("kill", "-s", "KILL", m.conteneur))
    minuterie.start()
    try:
        for i in range(0, len(L), LOT):
            m.ecrire(L[i:i + LOT])
            confirmes = i + LOT
        coupe = False
    except Exception as e:
        coupe = True
    minuterie.join()
    reprise = m.demarrer()
    m.finir()
    presents = m.ids()
    perdus = sum(i not in presents for i in ids[:confirmes])
    apres = interroger(m, presents)
    docker("restart", m.conteneur)  # un redémarrage propre répare-t-il ?
    m.attendre()
    m.finir()
    apres_redemarrage = interroger(m, presents)
    m.ecrire(L[confirmes:confirmes + LOT])  # on reprend l'écriture là où elle s'est arrêtée
    essais.append({"coupure_apres_s": duree, "coupe_en_pleine_ecriture": coupe, "confirmes": confirmes, "perdus": perdus,
                   "ecrits_non_confirmes": len(presents) - (confirmes - perdus), "lot": LOT,
                   "reprise_s": round(reprise, 1), "apres_reprise": apres, "apres_second_redemarrage": apres_redemarrage,
                   "ecriture_reprise": m.compter() >= confirmes - perdus + LOT, "charge": charge()})
    print(essais[-1], flush=True)
ecrire("coupure", nom, "x10", {"essais": essais})
