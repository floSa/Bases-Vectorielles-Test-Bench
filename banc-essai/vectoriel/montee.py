"""Monter ChromaDB de 0.6.3 à 1.5.9 en gardant ses fichiers : lisible ? et que deviennent les lignes mortes ?

  uv run python banc-essai/vectoriel/montee.py
"""

import time

import numpy as np

from commun import DONNEES, K, charger, ecrire, exact, rappel
from moteurs import COMPOSE, LOT, Chroma063, Chroma159, docker

L, V, Q, Vq = charger("reel")
ids = np.array([l["id"] for l in L])
E = []


def releve(quoi, m):
    r = np.mean([rappel(m.chercher(q.tolist(), K), ids[exact(V, q, K)]) for q in Vq])
    E.append({"etat": quoi, "passages": m.compter(), "lignes_mortes": m.lignes_mortes(), "disque_mo": round(m.disque_mo()),
              "rappel_50": round(float(r), 4), "metadonnees_de_collection": m.c.metadata})
    print(E[-1], flush=True)


a, b = Chroma063(), Chroma159()
a.demarrer(neuf=True)
for tour in range(3):
    if tour:
        a.vider()
    a.creer()
    for i in range(0, len(L), LOT):
        a.ecrire(L[i:i + LOT])
a.c.modify(metadata={"embedding_model": "modele-du-contrat"})
releve("0.6.3, deux collections supprimées puis réécrites", a)
docker("stop", a.conteneur)
d = DONNEES / "montee"
d.mkdir(parents=True, exist_ok=True)
docker("cp", f"{a.conteneur}:{a.donnees}/.", str(d))
b.detruire()
docker("compose", "-f", str(COMPOSE), "--profile", b.nom, "create", b.nom)
docker("cp", f"{d}/.", f"{b.conteneur}:{b.donnees}")
t = time.perf_counter()
b.demarrer()
E.append({"premier_demarrage_en_1.5.9_s": round(time.perf_counter() - t, 1)})
releve("1.5.9 sur les fichiers de 0.6.3", b)
b.ecrire([{**l, "id": l["id"] + "-bis"} for l in L[:LOT]])
b.c.delete(ids=[l["id"] + "-bis" for l in L[:LOT]])
print(b.entretien())
releve("1.5.9 après écriture, suppression et chroma vacuum", b)
b.detruire()
docker("run", "--rm", "--name", "banc-vec-menage", "-v", f"{d}:/d", "--entrypoint", "sh", "chromadb/chroma:0.6.3", "-c", "rm -rf /d/* && chown $(stat -c %u:%g /d) /d")
d.rmdir()
ecrire("montee", "chroma063-vers-159", "reel", {"releves": E})
