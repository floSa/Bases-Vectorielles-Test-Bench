# Résultats en tableaux

Écrit par `banc-essai/vectoriel/resume.py` depuis `resultats/vectoriel/*.json`. Ne pas modifier à la main.

## Recherche, 9 807 passages

Rappel : part des 50 vrais plus proches retrouvée. Latence en ms, médiane / 95e centile, un client.

| Base | Rappel sans filtre | Pire question | Latence | Filtre ouvrage | Filtre document | Filtre langue rare | Recherches refusées | Charge machine |
|---|---|---|---|---|---|---|---|---|
| ChromaDB 1.5.9 | 97,3 % | 86 % | 12,7 / 24,9 | 99,3 % ; 28,1 / 53,1 | 99,9 % ; 22,4 / 45,7 | 99,8 % ; 19,8 / 38,8 | 0 / 600 | 32.8 |
| Qdrant 1.21.0 | 100,0 % | 100 % | 8,5 / 18,8 | 100,0 % ; 7,8 / 17,1 | 100,0 % ; 8,1 / 30,1 | 100,0 % ; 7,0 / 17,5 | 0 / 600 | 24.1 |
| pgvector 1.0.0 | 94,6 % | 72 % | 3,5 / 15,3 | 95,8 % ; 5,1 / 19,2 | 100,0 % ; 1,7 / 2,8 | 100,0 % ; 2,4 / 3,3 | 0 / 600 | 26.3 |

| Base | Écriture et index (s) | Disque (Mo) | Mémoire (Mo) | 1 client (req/s) | 8 clients (req/s) | 8 clients, latence | Hybride par la base |
|---|---|---|---|---|---|---|---|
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

## Qualité sur 150 questions

Nombre de questions dont le bon passage arrive dans les 10 premiers. « Gagnées » et « perdues » : contre l'hybride de l'agent.

| Recherche | Avant reclassement | Après reclassement | Premier rang, après | Gagnées / perdues, après |
|---|---|---|---|---|
| référence | vecteurs seuls (calcul exact) | 113 | 127 | 112 | 4 / 12 |
| référence | mots seuls (BM25 de l'agent) | 101 | 106 | 97 | 0 / 29 |
| référence | hybride de l'agent (calcul exact) | 124 | 135 | 121 | 0 / 0 |
| chroma063 | vecteurs seuls | 113 | 127 | 112 | 4 / 12 |
| chroma063 | hybride refait dans l'agent | 124 | 135 | 121 | 0 / 0 |
| chroma159 | vecteurs seuls | 113 | 126 | 111 | 4 / 13 |
| chroma159 | hybride refait dans l'agent | 124 | 134 | 120 | 0 / 1 |
| pgvector | vecteurs seuls | 111 | 124 | 109 | 4 / 15 |
| pgvector | hybride refait dans l'agent | 124 | 134 | 120 | 0 / 1 |
| pgvector | mots seuls, par la base | 50 | 69 | 68 | 0 / 66 |
| pgvector | hybride fait par la base | 111 | 124 | 112 | 1 / 12 |
| pgvector | hybride fait par la base (ts_rank) | 121 | 133 | 120 | 1 / 3 |
| qdrant | vecteurs seuls | 113 | 127 | 112 | 4 / 12 |
| qdrant | hybride refait dans l'agent | 124 | 135 | 121 | 0 / 0 |
| qdrant | mots seuls, par la base | 102 | 109 | 97 | 2 / 28 |
| qdrant | hybride fait par la base | 123 | 137 | 121 | 2 / 0 |

## Cinq suppressions de collection, puis réécriture

| Base | Durée d'un tour (s) | Disque au départ (Mo) | Disque après 5 tours | Après entretien | Lignes mortes après 5 tours | Rappel avant / après |
|---|---|---|---|---|---|---|
| ChromaDB 1.5.9 | 18,9 | 58 | 132 | 130 | 0 | 97,4 / 97,3 % |
| Qdrant 1.21.0 | 5,8 | 55 | 54 | 55 | sans objet | 100,0 / 100,0 % |
| pgvector 1.0.0 | 13,6 | 183 (table : 57) | 552 (table : 57) | 552 (table : 57) | sans objet | 94,5 / 94,8 % |

## Cinq réécritures de chaque document

| Base | Durée d'un tour (s) | Disque au départ (Mo) | Disque après 5 tours | Après entretien | Lignes mortes après 5 tours | Rappel avant / après |
|---|---|---|---|---|---|---|
| ChromaDB 1.5.9 | 48,4 | 58 | 177 | 142 | 0 | 97,4 / 97,3 % |
| Qdrant 1.21.0 | 4,8 | 55 | 91 | 91 | sans objet | 100,0 / 97,4 % |
| pgvector 1.0.0 | 9,3 | 183 (table : 57) | 557 (table : 175) | 558 (table : 175) | sans objet | 94,6 / 94,4 % |

## Coupure brutale pendant l'écriture (3 essais par base)

| Base | Passages confirmés | Perdus | Écrits sans confirmation | Reprise (s) | Recherches refusées sur 150 | Après un second redémarrage | Rappel des autres |
|---|---|---|---|---|---|---|---|
| pgvector 1.0.0 | 3500 ; 7000 ; 9500 | 0 ; 0 ; 0 | 0 ; 0 ; 0 | 2,1 ; 2,1 ; 2,3 | 0 ; 0 ; 0 | 0 ; 0 ; 0 | 95,1 ; 93,8 ; 94,6 |
