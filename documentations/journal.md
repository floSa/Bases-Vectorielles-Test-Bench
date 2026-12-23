# Journal

## 24 décembre 2026 : banc complet

**Conditions.** Machine de bureau (12 cœurs, 31 Go) partagée avec d'autres travaux ; charge système de 6 à 38 pendant les essais, notée dans chaque résultat. Une base à la fois, plafonnée à 3 Go et 4 cœurs. Client Python sur la même machine.

**Réglages.** Ceux d'usine, sauf :

- distance euclidienne partout : c'est celle que les deux projets obtiennent sans l'avoir demandée ;
- PostgreSQL : `shared_buffers` à 768 Mo et `maintenance_work_mem` à 512 Mo, valeurs habituelles pour 3 Go ;
- Qdrant : index de mots natif avec score BM25, mêmes règles de découpage que l'agent ;
- index créés avant l'écriture partout, comme dans une ingestion au fil de l'eau ;
- le client ChromaDB 1.5.9 parle aux deux serveurs, comme le fait l'agent.

**Volume dix fois plus grand.** Neuf copies de chaque passage : vecteur bruité (cosinus médian de 0,89 avec l'original), texte recomposé à partir de deux passages, documents renommés.

**Incidents, et ce qu'ils ont appris.**

- ChromaDB 0.6.3 refuse certaines recherches filtrées (« Cannot return the results in a contigious 2D array »). Vu sur une construction de l'index sur trois (deux au volume réel, une à dix fois ce volume) : l'index est bâti au hasard, le refus dépend du tirage. Le premier essai s'est arrêté dessus et n'a pas de fichier de résultat ; le banc compte désormais les refus au lieu de s'arrêter.
- ChromaDB 0.6.3 a rendu une erreur interne à la recherche après une coupure brutale (1 essai sur 9, en trois séries). La première série a arrêté le programme ; son fichier a été écrit depuis le journal d'exécution, et le dit. L'essai vérifie maintenant si un second redémarrage répare.
- Le client ChromaDB 0.6.3 ne sait pas parler au serveur 1.5.9 (`KeyError: '_type'` à l'ouverture d'une collection). Le client et le serveur de l'ingestion se changent donc ensemble. L'inverse, client 1.5.9 et serveur 0.6.3, fonctionne.
- La commande officielle de nettoyage de 0.6.3 s'appelle depuis Python dans l'image : `python -m chromadb.cli.cli utils vacuum`.
- Qdrant reste à l'état « grey » après un redémarrage : l'indexation de fond attend la prochaine écriture. Les recherches fonctionnent.
- Qdrant n'accepte de restaurer que depuis son dossier de sauvegardes.
- PostgreSQL : le disque total monte à cause de son journal d'écriture, plafonné à 1 Go par défaut. La taille de la table est donnée à part.
- L'hybride refait dans l'agent n'a été mesuré à 98 070 passages qu'avec ChromaDB 0.6.3 : le temps est passé dans l'index de mots en Python, pas dans la base.

**Suite, le 24 décembre 2026 au soir.** La mise à jour de ChromaDB est appliquée dans le projet d'ingestion, essayée sur un corpus fictif et sur une copie de la vraie base (6 124 passages recopiés à l'identique, 0 ligne morte après cinq réindexations). Reste la réingestion du corpus réel.
