"""Rassemble les résultats les plus récents en tableaux : écrit banc-essai/resultats/resume.md."""

import json

from commun import RESULTATS

NOMS = {"chroma063": "ChromaDB 0.6.3", "chroma159": "ChromaDB 1.5.9", "qdrant": "Qdrant 1.21.0",
        "pgvector": "pgvector 1.0.0", "pgvector-ef100": "pgvector, ef_search 100"}
VOL = {"reel": "9 807 passages", "x10": "98 070 passages"}


def lire(etape, moteur, volume):
    f = sorted(RESULTATS.glob(f"{etape}-20*-{moteur}-{volume}.json"))
    return json.loads(f[-1].read_text()) if f else None


def fr(x, n=0):
    return "—" if x is None else f"{x:,.{n}f}".replace(",", " ").replace(".", ",")


def tableau(titres, lignes):
    return "\n".join(["| " + " | ".join(titres) + " |", "|" + "---|" * len(titres),
                      *("| " + " | ".join(map(str, l)) + " |" for l in lignes)]) + "\n"


S = ["# Résultats en tableaux", "", "Écrit par `banc-essai/vectoriel/resume.py` depuis `resultats/vectoriel/*.json`. Ne pas modifier à la main.", ""]
for vol, titre in VOL.items():
    for etape in ("recherche", "recherche-bis"):
        R = [(NOMS[m], r) for m in NOMS if (r := lire(etape, m, vol))]
        if not R:
            continue
        S += [f"## Recherche, {titre}" + (" (second passage)" if etape.endswith("bis") else ""), "",
              "Rappel : part des 50 vrais plus proches retrouvée. Latence en ms, médiane / 95e centile, un client.",
              "Mémoire : hors cache de fichiers du système. Qdrant y lit ses vecteurs, son chiffre est donc flatteur.", ""]
        S.append(tableau(["Base", "Rappel sans filtre", "Pire question", "Latence", "Filtre ouvrage", "Filtre document", "Filtre langue rare", "Recherches refusées", "Charge machine"], [
            [n, fr(100 * r["recherche"]["sans"]["rappel_50"], 1) + " %", fr(100 * r["recherche"]["sans"]["pire_rappel_50"]) + " %",
             *(("" if f == "sans" else fr(100 * r["recherche"][f]["rappel_50"], 1) + " % ; ") + f"{fr(r['recherche'][f]['mediane_ms'], 1)} / {fr(r['recherche'][f]['p95_ms'], 1)}" for f in ("sans", "ouvrage", "document", "langue_rare")),
             f"{sum(x.get('questions_en_erreur', 0) for x in r['recherche'].values())} / 600", fr(r["recherche"]["sans"]["charge"][0], 1)] for n, r in R]))
        S.append(tableau(["Base", "Écriture et index (s)", "Disque (Mo)", "Mémoire (Mo)", "1 client (req/s)", "8 clients (req/s)", "8 clients, latence", "Hybride par la base"], [
            [n, fr(r.get("ecriture_et_index_s"), 1), fr(r["disque_mo"]) + (f" (table : {fr(r['table_et_index_mo'])})" if "table_et_index_mo" in r else ""),
             fr(r["memoire_apres_recherche_mo"]), r["simultanes"]["1"]["requetes_par_s"], r["simultanes"]["8"]["requetes_par_s"],
             f"{fr(r['simultanes']['8']['mediane_ms'], 1)} / {fr(r['simultanes']['8']['p95_ms'], 1)}",
             f"{fr(r['hybride_natif']['mediane_ms'], 1)} / {fr(r['hybride_natif']['p95_ms'], 1)}" if "hybride_natif" in r else "non mesuré" if n.startswith("pgvector") else "n'existe pas"] for n, r in R]))
        B = [(n, r["sauvegarde"]) for n, r in R if "sauvegarde" in r]
        if B:
            S += ["### Sauvegarde puis restauration", "", tableau(["Base", "Sauver (s)", "Restaurer (s)", "Taille (Mo)", "Mêmes passages", "Rappel après"], [
                [n, fr(b["sauver_s"], 1), fr(b["restaurer_s"], 1), fr(b["taille_mo"]), "oui" if b["memes_identifiants"] else "NON", fr(100 * b["rappel_50_apres"], 1) + " %"] for n, b in B])]
    A = [(NOMS[m], r) for m in NOMS if (r := lire("hybride-agent", m, vol))]
    if A:
        S += [f"## Hybride refait dans l'agent, {titre}", "", tableau(["Base", "Construire l'index des mots (s)", "Mémoire ajoutée à l'agent (Mo)", "Latence (ms)"], [
            [n, fr(r["construction_totale_s"], 1), fr(r["memoire_ajoutee_a_l_agent_mo"]), f"{fr(r['mediane_ms'], 1)} / {fr(r['p95_ms'], 1)}"] for n, r in A])]
q = lire("qualite", "tous", "reel")
S += [f"## Qualité sur {q['questions']} questions", "", "Nombre de questions dont le bon passage arrive dans les 10 premiers. « Gagnées » et « perdues » : contre l'hybride de l'agent.", "",
      tableau(["Recherche", "Avant reclassement", "Après reclassement", "Premier rang, après", "Gagnées / perdues, après"], [
          [n.replace(" | ", " : "), c["avant"]["top10"], c["apres_reclassement"]["top10"], c["apres_reclassement"]["premier"],
           f"{c['apres_reclassement']['top10_gagnees']} / {c['apres_reclassement']['top10_perdues']}"] for n, c in q["classements"].items()])]
for mode, titre in (("collection", "Cinq suppressions de collection, puis réécriture"), ("documents", "Cinq réécritures de chaque document")):
    S += [f"## {titre}", "", tableau(["Base", "Durée d'un tour (s)", "Disque au départ (Mo)", "Disque après 5 tours", "Après entretien", "Lignes mortes après 5 tours", "Rappel avant / après"], [
        [NOMS[m], fr(sum(x["duree_s"] for x in r["releves"][1:6]) / 5, 1), *(fr(x["disque_mo"]) + (f" (table : {fr(x['table_et_index_mo'])})" if "table_et_index_mo" in x else "") for x in (r["releves"][0], r["releves"][5], r["releves"][6])),
         fr(r["releves"][5]["lignes_mortes"]) if "lignes_mortes" in r["releves"][5] else "sans objet",
         f"{fr(100 * r['releves'][0]['rappel_50'], 1)} / {fr(100 * r['releves'][6]['rappel_50'], 1)} %"] for m in NOMS if (r := lire(f"reecritures-{mode}", m, "reel"))])]
S += ["## Coupure brutale pendant l'écriture", "", "Rappel mesuré sur les recherches qui aboutissent. Un essai par ligne.", ""]
C = []
for m in NOMS:
    for f in sorted(RESULTATS.glob(f"coupure-20*-{m}*-x10.json")):
        for e in json.loads(f.read_text())["essais"]:
            if "erreur_a_la_recherche" in e:
                C.append([NOMS[m], f"{e['coupure_apres_s']} s", "—", "—", "—", "—", e["erreur_a_la_recherche"], "—"])
                continue
            x = e.get("apres_reprise", {"rappel_50": e.get("rappel_50_apres"), "recherches_en_erreur": 0})
            C.append([NOMS[m], f"{e['coupure_apres_s']} s", fr(e["confirmes"]), fr(e["perdus"]), fr(e["ecrits_non_confirmes"]), fr(e["reprise_s"], 1),
                      f"{x['recherches_en_erreur']} / 150", "—" if x["rappel_50"] is None else fr(100 * x["rappel_50"], 1) + " %"])
S.append(tableau(["Base", "Coupée après", "Passages confirmés", "Perdus", "Écrits sans confirmation", "Reprise (s)", "Recherches refusées", "Rappel"], C))
if m := lire("montee", "chroma063-vers-159", "reel"):
    S += ["## Montée de ChromaDB 0.6.3 vers 1.5.9 sur les mêmes fichiers", "", tableau(["État", "Passages", "Lignes mortes", "Disque (Mo)", "Rappel"], [
        [e["etat"], fr(e["passages"]), fr(e["lignes_mortes"]), fr(e["disque_mo"]), fr(100 * e["rappel_50"], 1) + " %"] for e in m["releves"] if "etat" in e])]
if r := lire("reclassement", "processeur-4-fils", "reel"):
    S += ["## L'étape suivante, pour comparer", "", f"Reclasser 50 passages sur processeur (4 fils) : {fr(r['mediane_ms'])} ms en médiane, {fr(r['p95_ms'])} ms au 95e centile.", ""]
(RESULTATS.parent / "resume.md").write_text("\n".join(S))
print("\n".join(S))
