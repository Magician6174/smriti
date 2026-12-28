"""Local evidence graph for synthetic V3 results. Labels are retrieval hints."""
import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from memory import CONCEPTS


class Graph:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            PRAGMA secure_delete = ON;
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY, title TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS observations (
                id TEXT PRIMARY KEY, memory TEXT NOT NULL REFERENCES memories ON DELETE CASCADE,
                captured_at TEXT NOT NULL, recorded_at TEXT NOT NULL, transcript TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS mentions (
                observation TEXT REFERENCES observations ON DELETE CASCADE,
                local_id TEXT, surface TEXT NOT NULL, kind TEXT NOT NULL,
                PRIMARY KEY(observation, local_id)
            );
            CREATE TABLE IF NOT EXISTS claims (
                observation TEXT REFERENCES observations ON DELETE CASCADE,
                local_id TEXT, evidence TEXT NOT NULL, predicate TEXT NOT NULL,
                concept TEXT, payload TEXT NOT NULL, PRIMARY KEY(observation, local_id)
            );
            CREATE INDEX IF NOT EXISTS concept_lookup ON claims(concept);
            CREATE TABLE IF NOT EXISTS edges (
                observation TEXT NOT NULL, claim TEXT NOT NULL, mention TEXT NOT NULL,
                role TEXT NOT NULL,
                FOREIGN KEY(observation, claim) REFERENCES claims ON DELETE CASCADE,
                FOREIGN KEY(observation, mention) REFERENCES mentions ON DELETE CASCADE
            );
        """)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def capture(self, title, transcript, result, captured_at, labels=None, *, memory_id=None):
        """Create a topic or append an observation to an explicitly chosen topic."""
        if result.grounding_errors(transcript) or not result.claims:
            raise ValueError("missing or ungrounded claims")
        if captured_at.utcoffset() is None:
            raise ValueError("capture time needs an offset")
        labels = labels or {}
        oid = uuid4().hex
        with self.db:
            if memory_id is None:
                memory_id = uuid4().hex
                self.db.execute("INSERT INTO memories VALUES (?,?)", (memory_id, title))
            self.db.execute("INSERT INTO observations VALUES (?,?,?,?,?)",
                            (oid, memory_id, captured_at.isoformat(),
                             datetime.now(timezone.utc).isoformat(), transcript))
            for m in result.mentions:
                self.db.execute("INSERT INTO mentions VALUES (?,?,?,?)", (oid, m.id, m.text, m.type))
            for c in result.claims:
                label = labels.get(c.evidence)
                if label is not None and label not in CONCEPTS:
                    raise ValueError("outside fixed vocabulary")
                self.db.execute("INSERT INTO claims VALUES (?,?,?,?,?,?)",
                                (oid, c.id, c.evidence, c.predicate, label, c.model_dump_json()))
                for arg in c.arguments:
                    if arg.mention_id is not None:
                        self.db.execute("INSERT INTO edges VALUES (?,?,?,?)",
                                        (oid, c.id, arg.mention_id, arg.role))
        return memory_id

    def recall(self, *, text=None, concept=None, memory_id=None):
        """Return evidence with its polarity and modality, never a synthesized fact."""
        if concept is not None and concept not in CONCEPTS:
            raise ValueError("unknown concept")
        rows = self.db.execute("""
            SELECT m.id AS memory_id, m.title, o.captured_at, c.concept, c.payload
            FROM claims c JOIN observations o ON c.observation=o.id
            JOIN memories m ON o.memory=m.id
            WHERE (:concept IS NULL OR c.concept=:concept)
              AND (:memory IS NULL OR m.id=:memory)
              AND (:text IS NULL OR instr(c.evidence,:text)>0 OR EXISTS (
                SELECT 1 FROM edges e JOIN mentions n
                  ON n.observation=e.observation AND n.local_id=e.mention
                WHERE e.observation=c.observation AND e.claim=c.local_id AND instr(n.surface,:text)>0))
            ORDER BY o.recorded_at, c.rowid
        """, dict(text=text, concept=concept, memory=memory_id))
        return [dict(memory_id=r["memory_id"], title=r["title"], captured_at=r["captured_at"],
                     concept=r["concept"], claim=json.loads(r["payload"])) for r in rows]

    def forget(self, memory_id):
        with self.db:
            return self.db.execute("DELETE FROM memories WHERE id=?", (memory_id,)).rowcount == 1


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description="Review local synthetic observations")
    parser.add_argument("database", type=Path)
    parser.add_argument("--text")
    parser.add_argument("--concept", choices=CONCEPTS)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("No such database")
    with Graph(args.database) as graph:
        for record in graph.recall(text=args.text, concept=args.concept):
            print(json.dumps(record, ensure_ascii=False))
