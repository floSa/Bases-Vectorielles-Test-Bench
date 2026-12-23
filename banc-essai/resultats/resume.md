# Résultats en tableaux

Écrit par `banc-essai/vectoriel/resume.py` depuis `resultats/vectoriel/*.json`. Ne pas modifier à la main.

## Recherche, 9 807 passages

Rappel : part des 50 vrais plus proches retrouvée. Latence en ms, médiane / 95e centile, un client.
Mémoire : hors cache de fichiers du système. Qdrant y lit ses vecteurs, son chiffre est donc flatteur.

| Base | Rappel sans filtre | Pire question | Latence | Filtre ouvrage | Filtre document | Filtre langue rare | Recherches refusées | Charge machine |
|---|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 97,3 % | 82 % | 13,7 / 19,6 | 99,4 % ; 47,3 / 75,3 | 99,9 % ; 19,8 / 29,6 | 99,8 % ; 25,6 / 33,9 | 0 / 600 | 13,7 |
| ChromaDB 1.5.9 | 97,3 % | 86 % | 12,7 / 24,9 | 99,3 % ; 28,1 / 53,1 | 99,9 % ; 22,4 / 45,7 | 99,8 % ; 19,8 / 38,8 | 0 / 600 | 32,8 |
| Qdrant 1.21.0 | 100,0 % | 100 % | 8,5 / 18,8 | 100,0 % ; 7,8 / 17,1 | 100,0 % ; 8,1 / 30,1 | 100,0 % ; 7,0 / 17,5 | 0 / 600 | 24,1 |
| pgvector 1.0.0 | 94,6 % | 72 % | 3,5 / 15,3 | 95,8 % ; 5,1 / 19,2 | 100,0 % ; 1,7 / 2,8 | 100,0 % ; 2,4 / 3,3 | 0 / 600 | 26,3 |

| Base | Écriture et index (s) | Disque (Mo) | Mémoire (Mo) | 1 client (req/s) | 8 clients (req/s) | 8 clients, latence | Hybride par la base |
|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 15,4 | 58 | 161 | 105 | 21 | 153,7 / 1 872,6 | n'existe pas |
| ChromaDB 1.5.9 | 15,4 | 58 | 144 | 73 | 115 | 65,1 / 111,0 | n'existe pas |
| Qdrant 1.21.0 | 4,2 | 54 | 79 | 81 | 201 | 33,9 / 80,9 | 11,2 / 23,9 |
| pgvector 1.0.0 | 14,2 | 183 (table : 57) | 121 | 407 | 2040 | 3,4 / 7,2 | 98,3 / 190,9 |

## Hybride refait dans l'agent, 9 807 passages

| Base | Construire l'index des mots (s) | Mémoire ajoutée à l'agent (Mo) | Latence (ms) |
|---|---|---|---|
| ChromaDB 0.6.3 | 1,2 | 46 | 94,7 / 169,9 |
| ChromaDB 1.5.9 | 2,0 | 46 | 118,2 / 198,6 |
| Qdrant 1.21.0 | 0,7 | 32 | 77,9 / 132,0 |
| pgvector 1.0.0 | 0,4 | 41 | 79,3 / 135,3 |

## Recherche, 98 070 passages

Rappel : part des 50 vrais plus proches retrouvée. Latence en ms, médiane / 95e centile, un client.
Mémoire : hors cache de fichiers du système. Qdrant y lit ses vecteurs, son chiffre est donc flatteur.

| Base | Rappel sans filtre | Pire question | Latence | Filtre ouvrage | Filtre document | Filtre langue rare | Recherches refusées | Charge machine |
|---|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 96,7 % | 62 % | 10,3 / 14,2 | 99,0 % ; 50,6 / 69,4 | 99,9 % ; 29,3 / 78,4 | 99,3 % ; 122,4 / 162,4 | 0 / 600 | 7,7 |
| ChromaDB 1.5.9 | 96,8 % | 74 % | 19,2 / 32,6 | 98,9 % ; 46,5 / 82,0 | 99,9 % ; 32,0 / 71,9 | 99,1 % ; 60,6 / 100,0 | 0 / 600 | 21,3 |
| Qdrant 1.21.0 | 94,1 % | 70 % | 3,9 / 7,7 | 100,0 % ; 3,8 / 5,5 | 100,0 % ; 3,0 / 5,0 | 100,0 % ; 4,6 / 7,4 | 0 / 600 | 10,6 |
| pgvector 1.0.0 | 92,2 % | 60 % | 3,1 / 5,3 | 100,0 % ; 6,1 / 9,4 | 100,0 % ; 2,1 / 8,2 | 93,0 % ; 11,0 / 38,9 | 0 / 600 | 9,0 |
| pgvector, ef_search 100 | 97,0 % | 68 % | 4,0 / 6,6 | 100,0 % ; 7,7 / 11,3 | 100,0 % ; 2,0 / 3,6 | 94,7 % ; 12,1 / 42,3 | 0 / 600 | 10,3 |

| Base | Écriture et index (s) | Disque (Mo) | Mémoire (Mo) | 1 client (req/s) | 8 clients (req/s) | 8 clients, latence | Hybride par la base |
|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 143,2 | 571 | 341 | 92 | 7 | 546,6 / 3 370,5 | n'existe pas |
| ChromaDB 1.5.9 | 237,7 | 571 | 335 | 52 | 98 | 73,1 / 155,2 | n'existe pas |
| Qdrant 1.21.0 | 106,3 | 311 | 113 | 249 | 707 | 9,7 / 22,4 | 5,2 / 8,7 |
| pgvector 1.0.0 | 125,0 | 1 493 (table : 534) | 600 | 315 | 1621 | 4,2 / 8,9 | 1 721,0 / 3 403,9 |
| pgvector, ef_search 100 | — | 1 070 (table : 528) | 578 | 208 | 1103 | 6,0 / 12,2 | non mesuré |

### Sauvegarde puis restauration

| Base | Sauver (s) | Restaurer (s) | Taille (Mo) | Mêmes passages | Rappel après |
|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 6,7 | 5,6 | 571 | oui | 96,7 % |
| ChromaDB 1.5.9 | 6,8 | 5,4 | 571 | oui | 96,8 % |
| Qdrant 1.21.0 | 2,5 | 8,3 | 311 | oui | 94,1 % |
| pgvector 1.0.0 | 24,4 | 28,9 | 201 | oui | 92,0 % |

## Recherche, 98 070 passages (second passage)

Rappel : part des 50 vrais plus proches retrouvée. Latence en ms, médiane / 95e centile, un client.
Mémoire : hors cache de fichiers du système. Qdrant y lit ses vecteurs, son chiffre est donc flatteur.

| Base | Rappel sans filtre | Pire question | Latence | Filtre ouvrage | Filtre document | Filtre langue rare | Recherches refusées | Charge machine |
|---|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 96,7 % | 62 % | 7,9 / 12,3 | 99,0 % ; 42,9 / 63,9 | 99,9 % ; 33,8 / 93,4 | 99,3 % ; 133,6 / 187,7 | 0 / 600 | 7,2 |

| Base | Écriture et index (s) | Disque (Mo) | Mémoire (Mo) | 1 client (req/s) | 8 clients (req/s) | 8 clients, latence | Hybride par la base |
|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | — | 571 | 305 | 124 | 24 | 187,8 / 1 152,2 | n'existe pas |

## Hybride refait dans l'agent, 98 070 passages

| Base | Construire l'index des mots (s) | Mémoire ajoutée à l'agent (Mo) | Latence (ms) |
|---|---|---|---|
| ChromaDB 0.6.3 | 7,5 | 407 | 587,3 / 955,8 |

## Qualité sur 150 questions

Nombre de questions dont le bon passage arrive dans les 10 premiers. « Gagnées » et « perdues » : contre l'hybride de l'agent.

| Recherche | Avant reclassement | Après reclassement | Premier rang, après | Gagnées / perdues, après |
|---|---|---|---|---|
| référence : vecteurs seuls (calcul exact) | 113 | 127 | 112 | 4 / 12 |
| référence : mots seuls (BM25 de l'agent) | 101 | 106 | 97 | 0 / 29 |
| référence : hybride de l'agent (calcul exact) | 124 | 135 | 121 | 0 / 0 |
| chroma063 : vecteurs seuls | 113 | 127 | 112 | 4 / 12 |
| chroma063 : hybride refait dans l'agent | 124 | 135 | 121 | 0 / 0 |
| chroma159 : vecteurs seuls | 113 | 126 | 111 | 4 / 13 |
| chroma159 : hybride refait dans l'agent | 124 | 134 | 120 | 0 / 1 |
| pgvector : vecteurs seuls | 111 | 124 | 109 | 4 / 15 |
| pgvector : hybride refait dans l'agent | 124 | 134 | 120 | 0 / 1 |
| pgvector : mots seuls, par la base | 50 | 69 | 68 | 0 / 66 |
| pgvector : hybride fait par la base | 111 | 124 | 112 | 1 / 12 |
| pgvector : hybride fait par la base (ts_rank) | 121 | 133 | 120 | 1 / 3 |
| qdrant : vecteurs seuls | 113 | 127 | 112 | 4 / 12 |
| qdrant : hybride refait dans l'agent | 124 | 135 | 121 | 0 / 0 |
| qdrant : mots seuls, par la base | 102 | 109 | 97 | 2 / 28 |
| qdrant : hybride fait par la base | 123 | 137 | 121 | 2 / 0 |

## Cinq suppressions de collection, puis réécriture

| Base | Durée d'un tour (s) | Disque au départ (Mo) | Disque après 5 tours | Après entretien | Lignes mortes après 5 tours | Rappel avant / après |
|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 10,6 | 58 | 332 | 320 | 49 035 | 97,2 / 97,3 % |
| ChromaDB 1.5.9 | 18,9 | 58 | 132 | 130 | 0 | 97,4 / 97,3 % |
| Qdrant 1.21.0 | 5,8 | 55 | 54 | 55 | sans objet | 100,0 / 100,0 % |
| pgvector 1.0.0 | 13,6 | 183 (table : 57) | 552 (table : 57) | 552 (table : 57) | sans objet | 94,5 / 94,8 % |

## Cinq réécritures de chaque document

| Base | Durée d'un tour (s) | Disque au départ (Mo) | Disque après 5 tours | Après entretien | Lignes mortes après 5 tours | Rappel avant / après |
|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 37,5 | 58 | 168 | 160 | 0 | 97,2 / 97,1 % |
| ChromaDB 1.5.9 | 48,4 | 58 | 177 | 142 | 0 | 97,4 / 97,3 % |
| Qdrant 1.21.0 | 4,8 | 55 | 91 | 91 | sans objet | 100,0 / 97,4 % |
| pgvector 1.0.0 | 9,3 | 183 (table : 57) | 557 (table : 175) | 558 (table : 175) | sans objet | 94,6 / 94,4 % |

## Coupure brutale pendant l'écriture

Rappel mesuré sur les recherches qui aboutissent. Un essai par ligne.

| Base | Coupée après | Passages confirmés | Perdus | Écrits sans confirmation | Reprise (s) | Recherches refusées | Rappel |
|---|---|---|---|---|---|---|---|
| ChromaDB 0.6.3 | 3 s | 2 000 | 0 | 0 | 2,8 | 0 / 150 | 98,7 % |
| ChromaDB 0.6.3 | 6 s | 3 500 | 0 | 0 | 2,9 | 0 / 150 | 89,4 % |
| ChromaDB 0.6.3 | 10 s | — | — | — | — | 500 Internal Server Error : KeyError(np.uint64(0)) | — |
| ChromaDB 0.6.3 | 3 s | 2 500 | 0 | 0 | 2,3 | 0 / 150 | 98,8 % |
| ChromaDB 0.6.3 | 6 s | 6 000 | 0 | 0 | 1,9 | 0 / 150 | 97,5 % |
| ChromaDB 0.6.3 | 10 s | 8 000 | 0 | 0 | 3,1 | 0 / 150 | 97,3 % |
| ChromaDB 0.6.3 | 3 s | 3 000 | 0 | 0 | 1,9 | 0 / 150 | 98,3 % |
| ChromaDB 0.6.3 | 6 s | 6 500 | 0 | 0 | 1,8 | 0 / 150 | 97,3 % |
| ChromaDB 0.6.3 | 10 s | 11 000 | 0 | 0 | 1,9 | 0 / 150 | 97,2 % |
| ChromaDB 1.5.9 | 3 s | 2 500 | 0 | 500 | 0,9 | 0 / 150 | 98,6 % |
| ChromaDB 1.5.9 | 6 s | 4 500 | 0 | 500 | 1,0 | 0 / 150 | 97,7 % |
| ChromaDB 1.5.9 | 10 s | 7 500 | 0 | 500 | 0,9 | 0 / 150 | 97,5 % |
| Qdrant 1.21.0 | 3 s | 10 500 | 0 | 500 | 3,7 | 0 / 150 | 100,0 % |
| Qdrant 1.21.0 | 6 s | 23 000 | 0 | 500 | 4,6 | 0 / 150 | 100,0 % |
| Qdrant 1.21.0 | 10 s | 43 000 | 0 | 0 | 6,2 | 0 / 150 | 97,8 % |
| pgvector 1.0.0 | 3 s | 3 500 | 0 | 0 | 2,1 | 0 / 150 | 95,1 % |
| pgvector 1.0.0 | 6 s | 7 000 | 0 | 0 | 2,1 | 0 / 150 | 93,8 % |
| pgvector 1.0.0 | 10 s | 9 500 | 0 | 0 | 2,3 | 0 / 150 | 94,6 % |

## Montée de ChromaDB 0.6.3 vers 1.5.9 sur les mêmes fichiers

| État | Passages | Lignes mortes | Disque (Mo) | Rappel |
|---|---|---|---|---|
| 0.6.3, deux collections supprimées puis réécrites | 9 807 | 19 614 | 167 | 97,2 % |
| 1.5.9 sur les fichiers de 0.6.3 | 9 807 | 19 614 | 167 | 97,1 % |
| 1.5.9 après écriture, suppression et chroma vacuum | 9 807 | 19 614 | 161 | 97,2 % |

## L'étape suivante, pour comparer

Reclasser 50 passages sur processeur (4 fils) : 2 035 ms en médiane, 5 133 ms au 95e centile.
