# Rejouer le banc

Prérequis : Docker, [uv](https://docs.astral.sh/uv/), 6 Go de mémoire libre, 5 Go de disque.

```bash
# 1. Des données : inventées, ou les siennes (format décrit en tête de preparer.py)
export BANC_DONNEES=$PWD/donnees/fictif   # avec les données inventées seulement
uv run python banc-essai/vectoriel/preparer.py --fictif
uv run --group modeles python banc-essai/vectoriel/preparer.py --passages passages.json --questions questions.json

# 2. Tout le banc, une base à la fois
banc-essai/tout.sh

# ou une étape, une base
MOTEURS=qdrant ETAPES=coupure banc-essai/tout.sh

# 3. Montée de ChromaDB, qualité après reclassement, tableaux
uv run python banc-essai/vectoriel/montee.py
uv run --group modeles python banc-essai/vectoriel/hybride.py noter
uv run python banc-essai/vectoriel/resume.py

# 4. Ménage : conteneurs, volumes et réseau du banc, rien d'autre
docker compose -f service/compose.yml --profile '*' down -v
```

`BANC_DONNEES` range aussi les résultats à côté des données : un essai sur données inventées n'écrase pas les résultats publiés.

| Fichier | Ce qu'il mesure |
|---|---|
| `vectoriel/moteurs.py` | les quatre bases derrière une même façade, avec leurs réglages |
| `vectoriel/recherche.py` | écriture, rappel face au calcul exact, filtres, latence, 8 clients, mémoire, disque, sauvegarde |
| `vectoriel/hybride.py` | recherche par sens et par mots : faite par la base ou refaite dans l'agent |
| `vectoriel/reecritures.py` | suppressions et réécritures répétées |
| `vectoriel/coupure.py` | arrêt brutal pendant une écriture |
| `vectoriel/montee.py` | passage de ChromaDB 0.6.3 à 1.5.9 sur les mêmes fichiers |

`donnees/` n'est jamais versionné : il contient les textes. Les résultats publiés ne contiennent que des nombres.
