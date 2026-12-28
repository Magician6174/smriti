import json
import tempfile
import unittest
from pathlib import Path
from cases import CASES
from extract_v2 import PROMPT, Result, messages, score
from pending import PendingNotes


def example():
    return Result.model_validate(dict(
        claims=[dict(id="c1", evidence="वहाँ कल जाना है।", intent="statement",
                     predicate="go", arguments=[dict(role="destination", text="वहाँ")],
                     time="future", time_text="कल", polarity="positive", modality="intended",
                     target_id=None, unresolved=["destination"])],
        operations=[], clarification=None, recall_ids=[]))


class Tests(unittest.TestCase):
    def setUp(self):
        self.case = next(c for c in CASES if c.name == "place")

    def test_prompt(self):
        for word in ("loan", "repay", "payment", "paise", "किसने"):
            self.assertNotIn(word, PROMPT.lower())
        self.assertEqual(len(CASES), len({c.name for c in CASES}))
        for case in CASES:
            system, user = messages(case)
            self.assertEqual(system["content"], PROMPT)
            self.assertEqual(json.loads(user["content"]), dict(utterance=case.text, context=case.context))
            self.assertNotIn(case.text, PROMPT)
        for node in [Result.model_json_schema(), *Result.model_json_schema()["$defs"].values()]:
            for prop in node["properties"].values():
                self.assertTrue(prop["description"])

    def test_defer_without_question(self):
        self.assertEqual(score(self.case, example()), [])

    def test_unsupported_change(self):
        r = example().model_dump()
        r["operations"] = [dict(op="update", claim_id="c1")]
        self.assertIn("unsupported operation", score(self.case, Result.model_validate(r)))

    def test_unknown_id(self):
        r = example()
        r.claims[0].target_id = "fake"
        self.assertIn("0: unknown target", score(self.case, r))

    def test_invented_detail(self):
        r = example()
        r.claims[0].arguments[0].text = "दिल्ली"
        self.assertIn("0: unsupported span", score(self.case, r))

    def test_deferred(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.db"
            notes = PendingNotes(path)
            notes.defer("N1", self.case.text, example().claims[0], "2026-12-28", 200, needs_resolution=True)
            notes.db.close()
            notes = PendingNotes(path)
            try:
                self.assertIn(self.case.text, notes.recall("N1", 100))
                self.assertFalse(notes.clarify("N1", "घर", {"a":"घर","b":"घर"}, 100))
                self.assertTrue(notes.clarify("N1", "घर", {"a":"घर"}, 101))
                self.assertFalse(notes.clarify("N1", "हॉल", {"b":"हॉल"}, 102))
                self.assertIsNone(notes.recall("N1", 102))
                notes.forget("N1")
                self.assertEqual(notes.db.execute("SELECT count(*) FROM notes").fetchone()[0], 0)
            finally:
                notes.db.close()

    def test_expiry(self):
        notes = PendingNotes(":memory:")
        self.addCleanup(notes.db.close)
        notes.defer("N1", self.case.text, example().claims[0], "2026-12-28", 200, needs_resolution=True)
        self.assertIsNone(notes.recall("N1", 200))


if __name__ == "__main__":
    unittest.main()
