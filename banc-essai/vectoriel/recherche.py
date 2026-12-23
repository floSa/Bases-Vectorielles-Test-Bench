"""Écriture, qualité face au calcul exact, latence, clients simultanés, mémoire, disque, sauvegarde.

  uv run python banc-essai/vectoriel/recherche.py <moteur> <reel|x10> [--sauvegarde]
"""

import argparse
import multiprocessing as mp
import shutil
import time

import numpy as np

from commun import DONNEES, K, centiles, charge, charger, ecrire, exact, rappel, rrf
from moteurs import LOT, MOTEURS

a = argparse.ArgumentParser()
a.add_argument("moteur", choices=MOTEURS)
a.add_argument("volume", choices=["reel", "x10"])
a.add_argument("--sauvegarde", action="store_true")
a.add_argument("--garder", action="store_true", help="base déjà remplie : ne pas la réécrire")


def client(args):
    moteur, vecteurs, tours, depart = args
    m = MOTEURS[moteur]()
    m.connecter()
    m.chercher(vecteurs[0], K)
    time.sleep(max(0, depart - time.time()))
    t0, ms = time.time(), []
    for _ in range(tours):
        for v in vecteurs:
            t = time.perf_counter()
            m.chercher(v, K)
            ms.append((time.perf_counter() - t) * 1000)
    return t0, time.time(), ms


def main():
    o = a.parse_args()
    L, V, Q, Vq = charger(o.volume)
    m = MOTEURS[o.moteur]()
    R = {"passages": len(L), "charge_debut": charge()}
    if o.garder:
        m.connecter()
    else:
        R["premier_demarrage_s"] = round(m.demarrer(neuf=True), 1)
        m.creer()
        t = time.perf_counter()
        for i in range(0, len(L), LOT):
            m.ecrire(L[i:i + LOT])
        R["ecriture_s"] = round(time.perf_counter() - t, 1)
        m.finir()
        R["ecriture_et_index_s"] = round(time.perf_counter() - t, 1)
    assert m.compter() == len(L)
    R["memoire_apres_ecriture_mo"] = round(m.memoire_mo())
    R["disque_mo"] = round(m.disque_mo())
    if hasattr(m, "table_mo"):
        R["table_et_index_mo"] = round(m.table_mo())

    ids = np.array([l["id"] for l in L])
    champ = {f: np.array([l["meta"][f] for l in L]) for f in ("collection", "source_path", "language")}
    ou = {}
    for i, l in enumerate(L):
        ou.setdefault(l["meta"]["element_id"], i)
    vecteurs = [v.tolist() for v in Vq]
    refs = [L[ou[next(g for g in q["gold"] if g in ou)]]["meta"] for q in Q]
    # sans filtre ; dans l'ouvrage de la réponse ; dans son document ; dans l'autre langue (filtre sans lien avec le sens)
    cas = {"sans": [None] * len(Q), "ouvrage": [{"collection": r["collection"]} for r in refs],
           "document": [{"source_path": r["source_path"]} for r in refs], "langue_rare": [{"language": "fr"}] * len(Q)}
    R["recherche"] = {}
    for nom, filtres in cas.items():
        att = []
        for v, f in zip(Vq, filtres):
            masque = None if f is None else champ[next(iter(f))] == next(iter(f.values()))
            att.append((ids[exact(V, v, K, masque)].tolist(), 1.0 if masque is None else float(masque.mean())))
        erreurs, message = 0, ""
        for v, f in zip(vecteurs, filtres):  # mise en route, non comptée ; une base peut refuser une recherche filtrée
            try:
                m.chercher(v, K, f)
            except Exception as err:
                erreurs, message = erreurs + 1, str(err)[:160]
        r50, r10, rendus, ms = [], [], [], []
        for tour in range(3):
            for v, f, (e, _) in zip(vecteurs, filtres, att):
                t = time.perf_counter()
                try:
                    x = m.chercher(v, K, f)
                except Exception:
                    x = []
                ms.append((time.perf_counter() - t) * 1000)
                if tour == 0:
                    r50.append(rappel(x, e)); r10.append(rappel(x[:10], e[:10])); rendus.append(len(x) / len(e))
        R["recherche"][nom] = {"part_gardee": round(float(np.mean([p for _, p in att])), 4),
                               "rappel_50": round(float(np.mean(r50)), 4), "rappel_10": round(float(np.mean(r10)), 4),
                               "pire_rappel_50": round(min(r50), 3), "rendus_sur_demandes": round(float(np.mean(rendus)), 4),
                               "questions_en_erreur": erreurs, **({"erreur": message} if erreurs else {}),
                               **centiles(ms), "charge": charge()}
        print(nom, R["recherche"][nom], flush=True)
    if m.hybride_natif and o.moteur != "pgvector-ef100":  # même requête de mots : déjà mesurée
        ms = []
        for tour in range(4 if o.volume == "reel" else 2):
            for v, q in zip(vecteurs, Q):
                t = time.perf_counter()
                m.hybride(v, q["question"], K)
                ms.append((time.perf_counter() - t) * 1000)
        R["hybride_natif"] = {**centiles(ms[len(Q):]), "charge": charge()}
        print("hybride", R["hybride_natif"], flush=True)
    R["simultanes"] = {}
    for n in (1, 8):
        with mp.get_context("spawn").Pool(n) as p:
            s = p.map(client, [(o.moteur, vecteurs, 1 if o.garder else 3, time.time() + 6)] * n, chunksize=1)
        ms = [x for _, _, y in s for x in y]
        R["simultanes"][n] = {**centiles(ms), "requetes_par_s": round(len(ms) / (max(f for _, f, _ in s) - min(d for d, _, _ in s))), "charge": charge()}
        print(n, "clients", R["simultanes"][n], flush=True)
    R["memoire_apres_recherche_mo"] = round(m.memoire_mo())

    if o.sauvegarde:
        d = DONNEES / "sauvegarde" / o.moteur
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        avant = m.ids()
        t = time.perf_counter()
        m.sauvegarder(d)
        s = time.perf_counter() - t
        t = time.perf_counter()
        m.restaurer(d)
        r = time.perf_counter() - t
        apres = np.mean([rappel(m.chercher(v, K), ids[exact(V, q, K)]) for v, q in zip(vecteurs, Vq)])
        R["sauvegarde"] = {"sauver_s": round(s, 1), "restaurer_s": round(r, 1),
                           "taille_mo": round(sum(f.stat().st_size for f in d.rglob("*") if f.is_file()) / 2**20),
                           "memes_identifiants": m.ids() == avant, "rappel_50_apres": round(float(apres), 4)}
        print(R["sauvegarde"], flush=True)
        shutil.rmtree(d, ignore_errors=True)
    R["charge_fin"] = charge()
    ecrire("recherche-bis" if o.garder and o.moteur != "pgvector-ef100" else "recherche", o.moteur, o.volume, R)


if __name__ == "__main__":
    main()
