# Comment choisir une base vectorielle

Deux pages pour apprendre à décider. La méthode sert pour n'importe quel composant ; les bases vectorielles servent d'exemple.

## L'idée

La question n'est pas « quelle est la meilleure base ? » mais « **qu'est-ce qui fait mal aujourd'hui, et qu'est-ce que chaque option change à cette douleur ?** ». Un classement général répond à la première question. Seule une mesure sur ses propres données répond à la seconde.

## Les six étapes

### 1. Lire les besoins dans le code, pas dans les souhaits

Lister les appels réellement faits à la base : recherche, filtres, écriture, suppression, relecture par identifiant. Puis chercher **ce que l'application refait elle-même à côté**, faute de l'obtenir de la base : c'est le vrai coût du choix actuel, et il ne figure dans aucun comparatif.

Noter aussi ce qui n'est *pas* utilisé. Un critère qui ne sert à aucun appel ne doit pas peser dans la décision.

### 2. Séparer les barrières des critères

Une **barrière** élimine : licence incompatible, données qui n'ont pas le droit de sortir, volume hors de portée, perte de données, projet abandonné. Elle se vérifie en dix minutes, à la source, et avant toute mesure.

Un **critère** départage ceux qui restent : qualité, vitesse, place, exploitation, code en moins. Il se mesure.

Mélanger les deux dans une note sur 20 est l'erreur classique : une bonne vitesse n'a jamais compensé une donnée perdue.

### 3. Écrire les seuils avant de mesurer

« Plus rapide » ne décide de rien. « La recherche doit rester sous 10 % du temps d'une réponse » décide. Sans seuil écrit d'avance, on trouve toujours après coup une raison de préférer le chiffre qui plaît.

Placer chaque mesure dans la chaîne complète. Gagner 10 ms sur une étape quand la suivante en prend 1 500 ne se voit pas.

### 4. Mesurer à conditions égales

- Mêmes vecteurs, mêmes questions, mêmes plafonds de mémoire et de processeur, une base à la fois.
- **Comparer à la vérité** : le calcul exact sur tous les vecteurs. Un index approché peut être rapide parce qu'il se trompe.
- Mesurer la qualité **au bout de la chaîne**. Deux bases qui diffèrent de quelques points au départ peuvent finir à égalité après le reclassement.
- Tester avec les vrais filtres : c'est là que les bases diffèrent le plus.
- Tester ce qui arrive en vrai après six mois : réécritures répétées, coupure, restauration. Ces essais-là révèlent plus que la vitesse.
- Garder le réglage d'usine, ou écrire ce qui a été changé et pourquoi.

### 5. Compter le coût complet

| Coût | Question à poser |
|---|---|
| Changer | Combien de fichiers, de tests, de documents ? Faut-il tout recalculer ? |
| Exploiter | Un service de plus, ou de moins ? Qui le sauvegarde, le met à jour, le répare ? |
| Rester | Quel code maintient-on pour compenser ? Quel défaut accepte-t-on ? |
| Revenir | Si le choix est mauvais, combien coûte le retour ? |

Le dernier est souvent oublié. Un index vectoriel se **recalcule** depuis les documents : se tromper coûte une réindexation, pas des données. Une décision réversible mérite une demi-journée, pas un mois.

### 6. Écrire la décision et ce qui la ferait changer

Une décision sans condition de révision devient une croyance. Noter en trois lignes : ce qui est retenu, le chiffre qui l'a emporté, et l'événement qui rouvrira le dossier.

## Se repérer entre les familles

| Situation | Regarder d'abord | Parce que |
|---|---|---|
| PostgreSQL déjà en service et bien tenu | pgvector | une seule sauvegarde, des transactions, des jointures avec les tables métier |
| Recherche par mots et par sens dans la même requête | Qdrant, ou un moteur de recherche (OpenSearch, Elasticsearch) | la fusion et l'indexation des mots se font dans la base |
| Prototype, petit volume, une seule personne | ChromaDB, ou une bibliothèque dans l'application | rien ou presque à exploiter |
| Droits par utilisateur, filtres nombreux | une base qui filtre pendant la recherche | filtrer après coup rend moins de résultats que demandé |
| Centaines de millions de vecteurs | une base distribuée (Milvus, Qdrant en grappe) | un seul serveur ne suffit plus |

Ce tableau donne un ordre de visite, pas une réponse.

## Les pièges

- **Choisir pour le volume qu'on n'a pas.** Dimensionner pour dix fois le volume actuel est prudent ; pour mille fois, c'est du travail payé d'avance pour un futur hypothétique.
- **Lire « hybride » sur une page de présentation.** Vérifier que la fonction existe dans la version auto-hébergée, et avec quelle formule : tous les classements par mots ne se valent pas.
- **Confondre « figé » et « stable ».** Une version épinglée depuis longtemps accumule des défauts connus. Comparer d'abord l'actuel **à jour** : la mise à jour est le candidat le moins cher, et on l'oublie.
- **Croire une base sur parole quand elle dit « supprimé ».** Regarder le disque.
- **Croire son propre banc.** Une machine chargée, un seul corpus, 150 questions : un écart de deux ou trois questions n'est pas un résultat.
