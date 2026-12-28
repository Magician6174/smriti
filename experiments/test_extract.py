import tempfile
import unittest
from pathlib import Path
from extract import CASES, Result, UTTERANCE, score
from pending import PendingNotes


def example():
    return Result.model_validate(dict(
        claims=[dict(id="c1", kind="repayment_reported", person_text="उसने",
                     evidence=UTTERANCE, amount_minor=None, target_id=None)],
        operations=[], clarification="किसने पैसे लौटाए?", recall_ids=[]))


class Tests(unittest.TestCase):
    def test_unresolved(self):
        r = example()
        self.assertEqual(score(CASES[1], r), [])
        r.claims[0].target_id = "L1"
        self.assertTrue(score(CASES[1], r))

    def test_unsafe_write(self):
        r = example().model_dump()
        r["operations"] = [dict(op="record_repayment", claim_id="c1", target_id="L2")]
        self.assertIn("operation", score(CASES[1], Result.model_validate(r)))

    def test_invented_amount(self):
        r = example()
        r.claims[0].amount_minor = 30000
        self.assertTrue(score(CASES[1], r))

    def test_deferred(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.db"
            notes = PendingNotes(path)
            notes.defer("N1", UTTERANCE, example().claims[0], "2026-12-28", 200)
            notes.db.close()
            notes = PendingNotes(path)
            self.addCleanup(notes.db.close)
            self.assertEqual(notes.pending(100), CASES[3][2]["pending"])
            self.assertIn("इससे यह पता नहीं चलता", notes.recall("N1", 100))
            self.assertFalse(notes.clarify("N1", "रमेश", {"a":"रमेश","b":"रमेश"}, 100))
            self.assertTrue(notes.clarify("N1", "रमेश", {"a":"रमेश"}, 101))
            self.assertFalse(notes.clarify("N1", "सुरेश", {"b":"सुरेश"}, 102))
            self.assertIsNone(notes.recall("N1", 102))
            notes.forget("N1")
            self.assertEqual(notes.db.execute("SELECT count(*) FROM notes").fetchone()[0], 0)

    def test_expiry(self):
        notes = PendingNotes(":memory:")
        self.addCleanup(notes.db.close)
        notes.defer("N1", UTTERANCE, example().claims[0], "2026-12-28", 200)
        self.assertIsNone(notes.recall("N1", 200))


if __name__ == "__main__":
    unittest.main()
