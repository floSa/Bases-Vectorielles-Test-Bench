"""Les bases du banc derrière une même façade : mêmes vecteurs, mêmes textes, mêmes métadonnées.

Réglages : ceux d'usine partout, sauf ce qui est écrit ici. Distance euclidienne pour toutes, car
c'est celle qu'obtiennent les deux projets (collection ChromaDB créée sans `hnsw:space`).
"""

from __future__ import annotations

import subprocess
import time
import uuid
from pathlib import Path

DIM = 384
LOT = 500  # taille de lot de l'ingestion
COMPOSE = Path(__file__).resolve().parents[2] / "service" / "compose.yml"
CHAMPS_FILTRES = ("source_path", "element_id", "collection", "language")


def docker(*args: str, check: bool = True) -> str:
    r = subprocess.run(["docker", *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"docker {' '.join(args)} : {r.stderr.strip()[-600:]}")
    return r.stdout


class Moteur:
    nom: str
    port: int
    donnees: str  # dossier des données dans le conteneur
    hybride_natif = False

    @property
    def conteneur(self) -> str:
        return f"banc-vec-{self.nom}"

    # --- cycle de vie
    def demarrer(self, neuf: bool = False) -> float:
        """Démarre le conteneur (volume vidé si `neuf`) et rend le temps avant la première réponse."""
        if neuf:
            self.detruire()
        t = time.perf_counter()
        docker("compose", "-f", str(COMPOSE), "--profile", self.nom, "up", "-d", self.nom)
        self.attendre()
        return time.perf_counter() - t

    def attendre(self, delai: float = 180) -> None:
        fin = time.time() + delai
        while True:
            try:
                self.connecter()
                return
            except Exception:
                if time.time() > fin:
                    raise
                time.sleep(0.2)

    def detruire(self) -> None:
        docker("rm", "-f", self.conteneur, check=False)
        docker("volume", "rm", "-f", self.conteneur, check=False)

    # --- mesures du conteneur
    def disque_mo(self) -> float:
        return int(docker("exec", self.conteneur, "du", "-sk", self.donnees).split()[0]) / 1024

    def memoire_mo(self) -> float:
        """Mémoire réellement tenue (anonyme et partagée), sans le cache de fichiers du système."""
        m = dict(l.split() for l in docker("exec", self.conteneur, "cat", "/sys/fs/cgroup/memory.stat").splitlines())
        return (int(m["anon"]) + int(m["shmem"])) / 2**20

    def entretien(self) -> str:
        return "aucun"


class Chroma(Moteur):
    COLLECTION = "banc"

    def connecter(self):
        import chromadb
        from chromadb.config import Settings

        self.client = chromadb.HttpClient(
            host="127.0.0.1", port=self.port, settings=Settings(anonymized_telemetry=False)
        )
        self.client.heartbeat()
        try:
            self.c = self.client.get_collection(self.COLLECTION, embedding_function=None)
        except Exception as e:
            if "exist" not in str(e).lower() and "not found" not in str(e).lower():
                raise

    def creer(self):
        self.c = self.client.create_collection(self.COLLECTION, embedding_function=None)

    def vider(self):
        self.client.delete_collection(self.COLLECTION)

    def ecrire(self, L):
        self.c.upsert(
            ids=[l["id"] for l in L], embeddings=[l["vec"] for l in L],
            documents=[l["doc"] for l in L], metadatas=[l["meta"] for l in L],
        )

    def finir(self):
        pass

    def compter(self):
        return self.c.count()

    def ids(self):
        out, n = set(), self.compter()
        for o in range(0, n, 5000):
            out |= set(self.c.get(limit=5000, offset=o, include=[])["ids"])
        return out

    def chercher(self, v, k, filtre=None):
        r = self.c.query(query_embeddings=[v], n_results=k, where=filtre,
                         include=["documents", "metadatas", "distances"])
        return r["ids"][0]

    def supprimer_document(self, sp):
        self.c.delete(where={"source_path": sp})

    def tous_les_textes(self):
        ids, docs, n = [], [], self.compter()
        for o in range(0, n, 2000):  # pagination de l'agent
            r = self.c.get(limit=2000, offset=o, include=["documents"])
            ids += r["ids"]
            docs += r["documents"]
        return ids, docs

    def par_ids(self, ids):
        return self.c.get(ids=ids, include=["documents", "metadatas"])["ids"]

    def lignes_mortes(self) -> int:
        """Passages encore dans le fichier alors que leur collection n'existe plus (lu sur une copie)."""
        import sqlite3
        import tempfile

        with tempfile.TemporaryDirectory() as t:
            for f in ("chroma.sqlite3", "chroma.sqlite3-wal"):
                docker("cp", f"{self.conteneur}:{self.donnees}/{f}", t, check=False)
            d = sqlite3.connect(f"{t}/chroma.sqlite3")
            return d.execute("SELECT count(*) FROM embeddings WHERE segment_id NOT IN (SELECT id FROM segments)").fetchone()[0]

    # Aucune sauvegarde à chaud documentée : arrêt, copie du dossier, redémarrage.
    def sauvegarder(self, dossier: Path):
        docker("stop", self.conteneur)
        docker("cp", f"{self.conteneur}:{self.donnees}/.", str(dossier))
        self.demarrer()

    def restaurer(self, dossier: Path):
        self.detruire()
        docker("compose", "-f", str(COMPOSE), "--profile", self.nom, "create", self.nom)
        docker("cp", f"{dossier}/.", f"{self.conteneur}:{self.donnees}")
        self.demarrer()


class Chroma063(Chroma):
    nom, port, donnees = "chroma063", 18101, "/chroma/chroma"

    def entretien(self):
        # commande officielle, base arrêtée
        docker("stop", self.conteneur)
        s = docker("run", "--rm", "--name", "banc-vec-entretien", "--entrypoint", "python", "-v", f"{self.conteneur}:{self.donnees}",
                   "chromadb/chroma:0.6.3", "-m", "chromadb.cli.cli", "utils", "vacuum", "--path", self.donnees, "--force")
        self.demarrer()
        return "chroma utils vacuum : " + " ".join(s.split())[-120:]


class Chroma159(Chroma):
    nom, port, donnees = "chroma159", 18102, "/data"

    def entretien(self):
        docker("stop", self.conteneur)
        r = subprocess.run(["docker", "run", "--rm", "--name", "banc-vec-entretien", "--entrypoint", "chroma", "-v", f"{self.conteneur}:{self.donnees}",
                            "chromadb/chroma:1.5.9", "vacuum", "--path", self.donnees, "--force"], capture_output=True, text=True)
        self.demarrer()
        return f"chroma vacuum (code {r.returncode}) : " + " ".join((r.stdout + r.stderr).split())[-160:]


class Qdrant(Moteur):
    nom, port, donnees = "qdrant", 18103, "/qdrant/storage"
    hybride_natif = True
    C = "banc"

    @staticmethod
    def pid(i: str) -> str:
        """Qdrant n'accepte qu'un entier ou un UUID : l'identifiant du passage en est dérivé."""
        return str(uuid.uuid5(uuid.NAMESPACE_URL, i))

    def connecter(self):
        from qdrant_client import QdrantClient

        self.q = QdrantClient(host="127.0.0.1", port=self.port, timeout=300)
        self.q.get_collections()

    def creer(self):
        from qdrant_client import models as m

        self.q.create_collection(self.C, vectors_config=m.VectorParams(size=DIM, distance=m.Distance.EUCLID))
        for f in CHAMPS_FILTRES:
            self.q.create_payload_index(self.C, f"meta.{f}", m.PayloadSchemaType.KEYWORD)
        # mêmes règles que le découpage de l'agent : minuscules, accents retirés, deux lettres au moins
        self.q.create_payload_index(self.C, "doc", m.TextIndexParams(
            type="text", tokenizer=m.TokenizerType.WORD, lowercase=True, ascii_folding=True, min_token_len=2,
            scoring=True))

    def vider(self):
        self.q.delete_collection(self.C)

    def ecrire(self, L):
        from qdrant_client import models as m

        self.q.upsert(self.C, wait=True, points=[
            m.PointStruct(id=self.pid(l["id"]), vector=l["vec"],
                          payload={"id": l["id"], "doc": l["doc"], "meta": l["meta"]}) for l in L])

    def finir(self):
        """Attend la fin de l'indexation de fond. « grey » : en pause jusqu'à la prochaine écriture (après un redémarrage)."""
        calme = 0
        while calme < 3:
            calme = calme + 1 if self.q.get_collection(self.C).status.value in ("green", "grey") else 0
            time.sleep(0.3)

    def compter(self):
        return self.q.count(self.C, exact=True).count

    def ids(self):
        out, suite = set(), None
        while True:
            pts, suite = self.q.scroll(self.C, limit=5000, offset=suite, with_payload=["id"])
            out |= {p.payload["id"] for p in pts}
            if suite is None:
                return out

    def _f(self, filtre):
        from qdrant_client import models as m

        return filtre and m.Filter(must=[
            m.FieldCondition(key=f"meta.{k}", match=m.MatchValue(value=v)) for k, v in filtre.items()])

    def chercher(self, v, k, filtre=None):
        r = self.q.query_points(self.C, query=v, limit=k, query_filter=self._f(filtre), with_payload=True)
        return [p.payload["id"] for p in r.points]

    def hybride(self, v, question, k):
        from qdrant_client import models as m

        r = self.q.query_points(self.C, limit=k, with_payload=True, query=m.RrfQuery(rrf=m.Rrf(k=60)), prefetch=[
            m.Prefetch(query=v, limit=k), m.Prefetch(query=m.TextQuery(text=question), using="doc", limit=k)])
        return [p.payload["id"] for p in r.points]

    def mots(self, question, k):
        from qdrant_client import models as m

        r = self.q.query_points(self.C, limit=k, with_payload=True, query=m.TextQuery(text=question), using="doc")
        return [p.payload["id"] for p in r.points]

    def supprimer_document(self, sp):
        from qdrant_client import models as m

        self.q.delete(self.C, points_selector=m.FilterSelector(filter=self._f({"source_path": sp})), wait=True)

    def tous_les_textes(self):
        ids, docs, suite = [], [], None
        while True:
            pts, suite = self.q.scroll(self.C, limit=2000, offset=suite, with_payload=["id", "doc"])
            ids += [p.payload["id"] for p in pts]
            docs += [p.payload["doc"] for p in pts]
            if suite is None:
                return ids, docs

    def par_ids(self, ids):
        return [p.payload["id"] for p in self.q.retrieve(self.C, [self.pid(i) for i in ids])]

    # À chaud, par l'API.
    def sauvegarder(self, dossier: Path):
        import urllib.request

        s = self.q.create_snapshot(self.C, wait=True)
        urllib.request.urlretrieve(f"http://127.0.0.1:{self.port}/collections/{self.C}/snapshots/{s.name}",
                                   dossier / "banc.snapshot")

    def restaurer(self, dossier: Path):
        self.demarrer(neuf=True)
        docker("cp", str(dossier / "banc.snapshot"), f"{self.conteneur}:/qdrant/snapshots/banc.snapshot")
        self.q.recover_snapshot(self.C, "file:///qdrant/snapshots/banc.snapshot", wait=True)
        self.finir()


class Pgvector(Moteur):
    nom, port, donnees = "pgvector", 18104, "/var/lib/postgresql/data"
    hybride_natif = True
    ef_search: int | None = None  # None : réglage d'usine (40)

    def connecter(self):
        import psycopg
        from pgvector.psycopg import register_vector

        self.pg = psycopg.connect(host="127.0.0.1", port=self.port, user="postgres", dbname="banc", autocommit=True)
        self.pg.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self.pg)
        if self.ef_search:
            self.pg.execute(f"SET hnsw.ef_search = {self.ef_search}")

    def creer(self):
        self.pg.execute("""
            CREATE EXTENSION IF NOT EXISTS unaccent;
            DROP TEXT SEARCH CONFIGURATION IF EXISTS banc_mots CASCADE;
            CREATE TEXT SEARCH CONFIGURATION banc_mots (COPY = simple);
            ALTER TEXT SEARCH CONFIGURATION banc_mots
              ALTER MAPPING FOR hword, hword_part, word WITH unaccent, simple;
            CREATE TABLE passages (
              id text PRIMARY KEY, doc text NOT NULL, meta jsonb NOT NULL, vec vector(384) NOT NULL,
              source_path text, element_id text, collection text, language text,
              mots tsvector GENERATED ALWAYS AS (to_tsvector('banc_mots', doc)) STORED);
            CREATE INDEX ON passages USING hnsw (vec vector_l2_ops);
            CREATE INDEX ON passages USING gin (mots);
            CREATE INDEX ON passages (source_path);
            CREATE INDEX ON passages (element_id);
            CREATE INDEX ON passages (collection);
            CREATE INDEX ON passages (language)""")

    def vider(self):
        self.pg.execute("DROP TABLE passages")

    def ecrire(self, L):
        import numpy as np
        from psycopg.types.json import Jsonb

        with self.pg.transaction(), self.pg.cursor() as c:
            c.executemany("""
                INSERT INTO passages (id, doc, meta, vec, source_path, element_id, collection, language)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO UPDATE SET doc=EXCLUDED.doc, meta=EXCLUDED.meta, vec=EXCLUDED.vec,
                  source_path=EXCLUDED.source_path, element_id=EXCLUDED.element_id,
                  collection=EXCLUDED.collection, language=EXCLUDED.language""",
                [(l["id"], l["doc"], Jsonb(l["meta"]), np.asarray(l["vec"], dtype="float32"),
                  *(l["meta"][f] for f in CHAMPS_FILTRES)) for l in L])

    def finir(self):
        self.pg.execute("ANALYZE passages")

    def compter(self):
        return self.pg.execute("SELECT count(*) FROM passages").fetchone()[0]

    def ids(self):
        return {r[0] for r in self.pg.execute("SELECT id FROM passages")}

    def _v(self, v):
        import numpy as np

        return np.asarray(v, dtype="float32")

    def chercher(self, v, k, filtre=None):
        ou = "WHERE " + " AND ".join(f"{f} = %s" for f in filtre) if filtre else ""
        r = self.pg.execute(f"SELECT id, doc, meta, vec <-> %s AS d FROM passages {ou} ORDER BY d LIMIT %s",
                            [self._v(v), *(filtre or {}).values(), k])
        return [x[0] for x in r]

    # Un des mots suffit (OU), comme BM25 ; ts_rank_cd ne pondère pas les mots rares.
    MOTS = """SELECT id, row_number() OVER (ORDER BY s DESC, id) AS r FROM (
                SELECT id, {rang} AS s FROM passages, (SELECT nullif(replace(
                  plainto_tsquery('banc_mots', %(q)s)::text, '&', '|'), '')::tsquery AS q) x
                WHERE mots @@ q ORDER BY s DESC, id LIMIT %(k)s) t"""
    RANG = "ts_rank_cd(mots, q, 1)"

    def mots(self, question, k):
        r = self.pg.execute(self.MOTS.format(rang=self.RANG) + " ORDER BY r", {"q": question, "k": k})
        return [x[0] for x in r]

    def hybride(self, v, question, k):
        r = self.pg.execute(f"""
            WITH d AS (SELECT id, row_number() OVER (ORDER BY d) AS r FROM (
                         SELECT id, vec <-> %(v)s AS d FROM passages ORDER BY d LIMIT %(k)s) t),
                 l AS ({self.MOTS.format(rang=self.RANG)}),
                 f AS (SELECT id, sum(1.0/(60+r)) AS s FROM (TABLE d UNION ALL TABLE l) u GROUP BY id
                       ORDER BY s DESC LIMIT %(k)s)
            SELECT p.id, p.doc, p.meta, f.s FROM f JOIN passages p USING (id) ORDER BY f.s DESC""",
            {"v": self._v(v), "q": question, "k": k})
        return [x[0] for x in r]

    def supprimer_document(self, sp):
        self.pg.execute("DELETE FROM passages WHERE source_path = %s", [sp])

    def tous_les_textes(self):
        r = self.pg.execute("SELECT id, doc FROM passages").fetchall()
        return [x[0] for x in r], [x[1] for x in r]

    def par_ids(self, ids):
        return [x[0] for x in self.pg.execute("SELECT id, doc, meta FROM passages WHERE id = ANY(%s)", [ids])]

    def table_mo(self) -> float:
        return self.pg.execute("SELECT pg_total_relation_size('passages')").fetchone()[0] / 2**20

    def entretien(self):
        self.pg.execute("VACUUM ANALYZE passages")
        return "VACUUM ANALYZE (l'automatique fait la même chose en fond)"

    # À chaud, par l'outil standard.
    def sauvegarder(self, dossier: Path):
        docker("exec", self.conteneur, "pg_dump", "-U", "postgres", "-Fc", "-f", "/tmp/banc.dump", "banc")
        docker("cp", f"{self.conteneur}:/tmp/banc.dump", str(dossier / "banc.dump"))

    def restaurer(self, dossier: Path):
        self.demarrer(neuf=True)
        docker("cp", str(dossier / "banc.dump"), f"{self.conteneur}:/tmp/banc.dump")
        self.pg.execute("DROP EXTENSION vector")
        docker("exec", self.conteneur, "pg_restore", "-U", "postgres", "-d", "banc", "/tmp/banc.dump")
        self.connecter()


class Pgvector100(Pgvector):
    """Même base, un seul réglage changé : hnsw.ef_search à 100, la valeur d'usine des deux autres."""

    ef_search = 100


MOTEURS = {"chroma063": Chroma063, "chroma159": Chroma159, "qdrant": Qdrant, "pgvector": Pgvector,
           "pgvector-ef100": Pgvector100}
