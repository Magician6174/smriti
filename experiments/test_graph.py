from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from extract import Result
from graph import Graph
from memory import CONCEPTS, rank


def fixture(text, predicate, subject, polarity="positive"):
    return Result.model_validate(dict(
        mentions=[dict(id="m1", text=subject, type="person")],
        claims=[dict(id="c1", evidence=text, intent="statement", predicate=predicate,
                     arguments=[dict(role="व्यक्ति", text=subject, mention_id="m1")],
                     polarity=polarity, modality="asserted", time="present", time_text=None)]))


class GraphTests(unittest.TestCase):
    def test_group_and_reopen(self):
        a = "रमेश को चाय पसंद है।"
        b = "गीता को चाय अच्छी नहीं लगती।"
        c = "मोहन जी मेरी बेटी के ससुर हैं।"
        # Deterministic test vectors exercise the grouping rule, not model accuracy.
        vectors = {s: [0, 0, 1] for pair in CONCEPTS.values() for s in pair}
        vectors.update({"पसंद होना": [1, .1, 0], "अच्छा लगना": [1, -.1, 0],
                        a: [1, 0, 0], b: [1, .02, 0], c: [0, 1, 0]})
        labels = rank([a, b, c], vectors)
        self.assertEqual(labels, {a: "prefers", b: "prefers", c: None})
        now = datetime.now(timezone.utc)
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "example.db"
            with Graph(db) as g:
                topic = g.capture("चाय", a, fixture(a, "पसंद होना", "रमेश"), now, labels)
                g.capture("चाय", b, fixture(b, "अच्छा लगना", "गीता", "negative"),
                          now, labels, memory_id=topic)
                g.capture("परिवार", c, fixture(c, "ससुर होना", "मोहन"), now, labels)
            with Graph(db) as g:
                hits = g.recall(concept="prefers")
                self.assertEqual([r["claim"]["polarity"] for r in hits], ["positive", "negative"])
                self.assertEqual(len(g.recall(memory_id=topic)), 2)
                self.assertEqual(g.recall(text="मोहन")[0]["claim"]["evidence"], c)
                self.assertTrue(g.forget(topic))
                self.assertEqual(g.recall(concept="prefers"), [])
                self.assertEqual(len(g.recall()), 1)
                self.assertEqual(g.db.execute("SELECT count(*) FROM edges").fetchone()[0], 1)

    def test_unknown_label_rolls_back(self):
        text = "रमेश आए।"
        with Graph(":memory:") as g:
            with self.assertRaises(ValueError):
                g.capture("भेंट", text, fixture(text, "आना", "रमेश"),
                          datetime.now(timezone.utc), {text: "invented"})
            self.assertEqual(g.db.execute("SELECT count(*) FROM memories").fetchone()[0], 0)

    def test_tied_neighbors_abstain(self):
        vectors = {s: [1, 0] for pair in CONCEPTS.values() for s in pair}
        vectors["अस्पष्ट"] = [1, 0]
        self.assertIsNone(rank(["अस्पष्ट"], vectors)["अस्पष्ट"])
