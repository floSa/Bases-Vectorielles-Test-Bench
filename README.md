# Bases vectorielles — banc d'essai et décision

**Pour un RAG personnel de moins de 30 000 passages : garder ChromaDB, mais le mettre à jour de 0.6.3 en 1.5.9. Migrer vers Qdrant ne se verrait pas aujourd'hui.**

Le doute sur ChromaDB était fondé pour la version en place, pas pour le produit. Même corpus de vrais livres, mêmes 150 questions, mêmes plafonds de mémoire et de processeur pour toutes les bases :

| | ChromaDB 0.6.3 (en place) | **ChromaDB 1.5.9** | Qdrant 1.21.0 | pgvector 1.0.0 |
|---|---|---|---|---|
| Bon passage dans les 10 premiers, chaîne complète (sur 150) | 135 | **134** | 137 | 133 à 134 |
| Lignes mortes après 5 réindexations | 49 035 | **0** | sans objet | sans objet |
| Disque après 5 réindexations (55 à 58 Mo au départ) | 332 Mo | **132 Mo** | 54 Mo | table à 57 Mo |
| Coupure brutale pendant l'écriture | aucune perte, mais recherche en erreur 1 fois sur 9 | **aucune perte** | aucune perte | aucune perte |
| 8 clients à la fois, 98 070 passages | 7 à 24 requêtes/s | **98 requêtes/s** | 707 requêtes/s | 1 621 requêtes/s |
| Recherche par sens et par mots faite par la base | non | **non** | oui, 5 à 11 ms | oui, mais moins bonne et lente |
| Coût pour y passer | — | **environ 5 fichiers** | environ 40 fichiers | environ 40 fichiers |

Lecture : une fois le reclassement passé, les bases se valent à deux ou trois questions près, ce qui n'est pas un écart. Ce qui les sépare, c'est le comportement dans la durée : le disque, les recherches refusées ou effondrées à plusieurs clients (défauts de 0.6.3), et le code que l'application doit porter à côté.

**Ce qui ferait choisir Qdrant** : plus de 30 000 passages, plusieurs utilisateurs à la fois, des droits par utilisateur, ou un ChromaDB qui reste sans version stable. pgvector est écarté pour un seul motif : PostgreSQL n'a pas de vrai BM25, l'index de mots resterait dans l'application.

## Lire

| Besoin | Page |
|---|---|
| La décision complète, son coût, le plan | [documentations/decision.md](documentations/decision.md) |
| Apprendre à choisir une base vectorielle (deux pages) | [documentations/choisir-une-base-vectorielle.md](documentations/choisir-une-base-vectorielle.md) |
| Tous les chiffres | [banc-essai/resultats/resume.md](banc-essai/resultats/resume.md) |
| Déroulé, réglages, incidents | [documentations/journal.md](documentations/journal.md) |

## Rejouer

```bash
export BANC_DONNEES=$PWD/donnees/fictif
uv run python banc-essai/vectoriel/preparer.py --fictif   # données inventées, aucun modèle à télécharger
banc-essai/tout.sh
```

Avec ses propres textes et les autres étapes : [banc-essai/README.md](banc-essai/README.md). Les textes du corpus réel ne sont pas dans ce dépôt ; seuls les nombres y sont.

## Arborescence

```text
service/        compose.yml : les quatre bases, versions figées par empreinte, ports 127.0.0.1
banc-essai/     vectoriel/ (le code du banc), resultats/ (JSON datés et resume.md), tout.sh
documentations/ la décision, la méthode, le journal
donnees/        textes et vecteurs, jamais versionnés
```

Pas de manuel d'interface, à la différence des autres bancs de la série : on compare des bases, pas un écran.

## Versions et licences

| Brique | Version | Licence |
|---|---|---|
| ChromaDB | 0.6.3 et 1.5.9 | Apache-2.0 |
| Qdrant | 1.21.0 | Apache-2.0 |
| pgvector, PostgreSQL | 1.0.0, 17 | licence PostgreSQL |
| rank-bm25 | 0.2.2 | Apache-2.0 |

Ce dépôt : MIT.
