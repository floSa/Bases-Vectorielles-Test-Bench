# Décision : quelle base pour le RAG en deux projets

Date des mesures : 24 décembre 2026. Tous les tableaux : [resume.md](../banc-essai/resultats/resume.md). La méthode : [choisir une base vectorielle](choisir-une-base-vectorielle.md).

Le système étudié : un pipeline d'ingestion écrit l'index, un agent de conversation le lit. Ils sont dans deux dépôts.

## Décision

**Garder ChromaDB, mais quitter la version 0.6.3 pour la 1.5.9 dès que possible. Ne pas migrer maintenant.**

Le doute était fondé pour la version en place, pas pour le produit. Qdrant est le successeur désigné ; les conditions qui déclenchent le changement sont écrites plus bas.

## 1. Les besoins, lus dans le code

| Besoin | Ce que fait le code | Poids |
|---|---|---|
| Volume | 6 124 passages vivants aujourd'hui ; 9 807 dans le banc ; 100 000 paraît un plafond plausible pour une bibliothèque personnelle | petit |
| Recherche par sens | 50 candidats par question, puis reclassement par un second modèle | central |
| Filtres pendant la recherche | **aucun aujourd'hui**. Les filtres servent à relire ou supprimer (par document, par élément) | secondaire, mais prévisible |
| Écriture | par lots de 500, un document à la fois : suppression du document puis réécriture | courant |
| Recherche par mots | **refaite dans l'agent** : il recharge tous les textes, construit un index BM25 en mémoire, le compare à la base à chaque question, et l'ingestion doit le prévenir après chaque série | le vrai coût caché |
| Utilisateurs simultanés | un seul, quelques-uns au plus | faible |
| Sauvegarde | aucune procédure écrite ; l'index se recalcule depuis les documents | faible |
| Structure et images | dans d'autres services, sans rapport avec ce choix | nul |

## 2. Les barrières

| Base | Licence (lue à la source) | Dernière version stable | Remarque |
|---|---|---|---|
| ChromaDB | Apache-2.0 | 1.5.9, 5 mai 2026 | aucune version stable depuis sept mois, des versions de développement jusqu'en octobre |
| Qdrant | Apache-2.0 | 1.21.0, 21 décembre 2026 | une version tous les mois environ |
| pgvector | licence PostgreSQL | 1.0.0, 8 décembre 2026 | demande PostgreSQL 15 ou plus récent |

Aucune n'est éliminée par sa licence. Deux points à connaître :

- **Failles de ChromaDB sans correctif.** La base OSV en liste quatre pour le paquet Python 1.5.9, dont une critique ([CVE-2026-45829](https://nvd.nist.gov/vuln/detail/CVE-2026-45829), exécution de code sans authentification). Elle vise le serveur écrit en Python. L'image Docker 1.5.9 contient le serveur écrit en Rust et **pas de Python du tout** (vérifié dans l'image), et l'auteur du [signalement](https://github.com/chroma-core/chroma/issues/6717) écrit lui-même que seul le serveur Python est touché. L'image 0.6.3, elle, contient le serveur Python et trois des quatre failles la citent. Dans tous les cas, ne jamais publier le port hors du réseau interne.
- **Recherche hybride de ChromaDB.** Elle est [réservée à l'offre en ligne](https://github.com/chroma-core/chroma/blob/1.5.9/docs/mintlify/cloud/search-api/overview.mdx) ; « prévue » pour la version installée chez soi, sans date. Une [proposition](https://github.com/chroma-core/chroma/pull/7949) en ce sens a été fermée sans être retenue.

## 3. Ce que disent les mesures

### La qualité est la même partout, une fois la chaîne complète

Questions, sur 150, dont le bon passage arrive dans les dix premiers :

| Recherche | Avant reclassement | Après reclassement |
|---|---|---|
| Vecteurs seuls, calcul exact | 113 | 127 |
| ChromaDB 0.6.3 et hybride refait dans l'agent (l'existant) | 124 | 135 |
| ChromaDB 1.5.9 et hybride refait dans l'agent | 124 | 134 |
| Qdrant, hybride fait par la base | 123 | **137** |
| pgvector, hybride fait par la base (meilleure des deux formules) | 121 | 133 |
| pgvector, hybride fait par la base (`ts_rank_cd`) | 111 | 124 |

Deux enseignements. Ajouter les mots aux vecteurs rapporte huit questions : l'hybride mérite sa place. Et l'écart entre 134, 135 et 137 est du bruit : **aucune base ne fait gagner en qualité**.

### La vitesse de la base ne se voit pas

Au volume réel, une recherche prend de 3 à 14 ms en médiane selon la base. Le reclassement qui suit prend environ 2 000 ms sur processeur (moins sur carte graphique, non mesuré ici). Gagner 10 ms est invisible.

### Ce qui se voit : le comportement dans la durée

| | ChromaDB 0.6.3 | ChromaDB 1.5.9 | Qdrant 1.21.0 | pgvector 1.0.0 |
|---|---|---|---|---|
| Disque, 5 suppressions et réécritures complètes | 58 puis 332 Mo | 58 puis 132 Mo | 55 puis 54 Mo | table stable à 57 Mo |
| Lignes mortes laissées | **49 035** | **0** | sans objet | sans objet |
| Disque, 5 réécritures de chaque document | 58 puis 168 Mo, 160 après entretien | 58 puis 177 Mo, 142 après entretien | 55 puis 91 Mo | table : 57 puis 175 Mo |
| Coupure brutale | aucune perte, mais **recherche en erreur dans 1 essai sur 9** | aucune perte, aucun refus | aucune perte, aucun refus | aucune perte, aucun refus |
| Huit clients à la fois, 98 070 passages | **de 7 à 24 requêtes/s, moins qu'avec un seul client** | 98 requêtes/s | 707 requêtes/s | 1 621 requêtes/s |
| Recherche filtrée refusée par erreur interne | vue sur 1 index construit sur 3 | jamais | jamais | jamais |
| Sauvegarde | base arrêtée | base arrêtée | à chaud | à chaud |

Un essai sur neuf contre zéro sur trois ne prouve pas que 0.6.3 résiste moins bien à une coupure ; cela prouve seulement que la panne existe. Elle n'a pas été reproduite, et on ignore si un redémarrage la répare.

ChromaDB 1.5.9 corrige le défaut des lignes mortes, mais son dossier continue de grossir, moins vite. À surveiller, pas à craindre : à ce volume, on parle de dizaines de mégaoctets.

### Le vrai prix de l'existant : l'index de mots dans l'agent

| Passages | Construire l'index | Mémoire en plus dans l'agent | Recherche hybride, dans l'agent | Recherche hybride, par Qdrant |
|---|---|---|---|---|
| 9 807 | 1 à 2 s | 46 Mo | 95 à 118 ms | 11 ms |
| 98 070 | 7,5 s | 407 Mo | 587 ms | 5 ms |

(Le 5 ms sous le 11 ms vient de la charge de la machine, plus forte au premier essai, et de l'index que Qdrant ne construit qu'à partir d'une certaine taille.)

Aujourd'hui c'est supportable. À dix fois le volume, non.

## 4. Pourquoi ne pas migrer maintenant

| | Mettre ChromaDB à jour | Passer à Qdrant | Passer à pgvector |
|---|---|---|---|
| Fichiers touchés | environ 5, dans l'ingestion seulement ; l'agent utilise déjà le client 1.5.9 | environ 40 dans les deux dépôts, dont une quinzaine de fichiers de tests ; plus une quarantaine de pages de documentation | autant, plus le schéma SQL |
| Données | les fichiers de 0.6.3 s'ouvrent tels quels en 1.5.9 (vérifié : mêmes passages, même rappel, métadonnées gardées). **Mais les lignes mortes restent**, même après `chroma vacuum` : 19 614 avant, 19 614 après. Pour s'en débarrasser, écrire dans un dossier neuf | copie des vecteurs existants, sans recalcul | copie des vecteurs existants, sans recalcul |
| Service en plus | non | non : il remplace ChromaDB | un de moins si l'on partage le PostgreSQL déjà là ; mais il est en version 15 Alpine, sans l'extension : il faut changer son image |
| Code retiré | 0 | environ 300 lignes hors commentaires (150 dans l'agent, 145 dans l'ingestion) et 1 000 lignes de tests | rien, sauf à accepter une recherche par mots moins bonne |
| Gain visible pour l'utilisateur | les défauts de 0.6.3 mesurés ici disparaissent | aucun au volume actuel | aucun |

Les nombres de fichiers viennent d'une recherche dans les deux dépôts ; aucune migration n'a été faite pour les vérifier.

Migrer rapporterait surtout du code en moins. C'est un vrai gain, mais ce code existe, il est testé, et il donne la même qualité. Le payer quarante fichiers n'a pas de sens tant que rien ne le demande.

pgvector est écarté pour une raison précise : sa recherche par sens est la plus rapide de toutes, mais PostgreSQL seul n'a pas de BM25 (des extensions en ajoutent un ; elles ne sont pas dans l'image testée et n'ont pas été évaluées). L'index de mots resterait donc dans l'agent, et la migration ne supprimerait pas le défaut principal.

## 5. Ce qui ferait changer la réponse

Un seul de ces faits suffit pour passer à Qdrant :

1. **Le corpus dépasse 30 000 passages** (cinq fois le volume actuel). L'index de mots de l'agent ralentit en proportion du volume : environ 0,2 s par recherche et 125 Mo à ce niveau, par interpolation entre les deux volumes mesurés.
2. **Plusieurs personnes utilisent l'agent en même temps** : le BM25 en Python occupe un cœur par question (déduit du code, non mesuré).
3. **Des droits par utilisateur ou par ouvrage** deviennent nécessaires : il faudrait les appliquer deux fois, dans la base et dans l'index de mots de l'agent. Un oubli d'un côté laisse fuir un texte.
4. **ChromaDB reste sans version stable jusqu'en juin 2027**, ou une faille touche le serveur Rust.
5. **La mise à jour en 1.5.9 échoue** sur les données réelles : à ce compte-là, autant réécrire pour Qdrant.

Et pour pgvector : si les passages devaient être joints à des tables métier, ou si PostgreSQL gagnait un vrai BM25 dans une extension acceptable.

## 6. Plan

### Maintenant : passer en 1.5.9

1. Arrêter l'ingestion et ChromaDB, copier le dossier de données : c'est le retour en arrière.
2. Changer l'image pour `chromadb/chroma:1.5.9`, et le point de montage : `/chroma/chroma` devient `/data`. **Oublier ce second point démarre une base vide, sans erreur.**
3. Passer **en même temps** le client de l'ingestion à `chromadb==1.5.9`, comme l'agent : le client 0.6.3 échoue face au serveur 1.5.9 (vérifié). La sonde `/api/v1/heartbeat` devient `/api/v2/heartbeat`.
4. Partir d'un dossier vide, puis soit réingérer, soit recopier passages et vecteurs depuis l'ancienne base (sans recalcul ; écrire 9 807 passages a pris 15 s). C'est le seul moyen vérifié de se débarrasser des lignes mortes : la montée sur place fonctionne, mais les garde.
5. Contrôler : nombre de passages, contrat entre les deux projets, treize questions de fumée, une réingestion d'un document, un redémarrage.

### Plus tard, si un seuil est franchi : passer à Qdrant

1. **Isoler** dans chaque projet les appels à la base derrière quelques fonctions (chercher, écrire, supprimer un document, relire par identifiant). Utile même sans migrer.
2. **Copier** l'index avec ses vecteurs dans Qdrant, sans recalcul. Les identifiants de passages deviennent des UUID calculés, l'original va dans les données du point.
3. **Lire en double** : l'agent interroge les deux bases sur les 150 questions ; continuer seulement si la qualité est au moins égale.
4. **Basculer la lecture**, avec l'hybride fait par la base. Garder l'ancien chemin une semaine derrière un réglage.
5. **Basculer l'écriture** de l'ingestion.
6. **Retirer** l'index de mots de l'agent, l'appel de réindexation, leurs tests, puis ChromaDB.

## 7. Limites de ces mesures

- Un seul corpus réel, presque tout en anglais, 150 questions. Un écart de deux ou trois questions n'est pas significatif.
- Machine partagée et chargée : les latences servent à comparer les ordres de grandeur, pas les millisecondes. La charge est notée avec chaque mesure.
- Le volume de 98 070 passages est dérivé du corpus réel : bon pour la vitesse, sans valeur pour la qualité.
- La coupure tue le processus, pas la machine. Une panne de courant n'est pas testée.
- La question traduite, que l'agent ajoute à la recherche, n'est pas rejouée.
- Non testés : écriture et lecture en même temps, plusieurs jours de service, quantification des vecteurs, réglages fins de chaque index.
