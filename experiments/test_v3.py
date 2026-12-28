import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from pydantic import ValidationError

from extract import PROMPT, Mention, Result, score
from hindi import CASES
from memory import Candidate, Clarification, CONCEPTS, choice_question, next_question, resolve, suggest


def sample():
    return dict(mentions=[dict(id="m1", type="place", text="वहाँ")],
                claims=[dict(id="c1", evidence="वहाँ कल जाना है।", intent="statement",
                             predicate="जाना", arguments=[dict(role="स्थान", text="वहाँ", mention_id="m1")],
                             polarity="positive", modality="intended", time="future", time_text="कल")])


class Tests(unittest.TestCase):
    def test_scope(self):
        for field in ("operations", "recall_ids", "target_id", "unresolved", "clarification"):
            self.assertNotIn(field, PROMPT)
            with self.assertRaises(ValidationError):
                Result.model_validate({**sample(), field: []})
        for case in CASES.values():
            self.assertNotIn(case.text, PROMPT)

    def test_references(self):
        data = sample()
        self.assertEqual(score(CASES["place"], Result.model_validate(data)), [])
        data["claims"][0]["arguments"][0]["mention_id"] = "unknown"
        with self.assertRaises(ValidationError):
            Result.model_validate(data)

    def test_grounding(self):
        result = Result.model_validate(sample())
        result.claims[0].time_text = "परसों"
        self.assertIn("unsupported evidence", score(CASES["place"], result))

    def test_same_name(self):
        brother = Candidate("id1", "भाई रमेश", ("रमेश",), frozenset({"परिवार"}))
        worker = Candidate("id2", "बिजली वाले रमेश", ("रमेश",), frozenset({"पंखा"}))
        people = [brother, worker]
        m = Mention(id="m", type="person", text="रमेश")
        chosen, options = resolve(m, people)
        self.assertIsNone(chosen)
        self.assertEqual(choice_question(options), "आपका मतलब भाई रमेश या बिजली वाले रमेश?")
        self.assertEqual(resolve(m, people, topic="पंखा")[0], worker)
        self.assertIsNone(resolve(m, people, focus="id1", topic="पंखा")[0])
        m.text = "उसने"
        self.assertEqual(resolve(m, people, focus="id1")[0], brother)
        self.assertIsNone(resolve(m, people)[0])

    def test_queue(self):
        now = datetime.now(timezone.utc)
        due = Clarification("1", "कहाँ जाना है?", now + timedelta(days=5))
        optional = Clarification("2", "कौन सी चाबी?", now, needed=False)
        urgent = Clarification("3", "कौन सी बात भूलनी है?", consequential_now=True)
        self.assertIsNone(next_question([optional, due], now))
        self.assertEqual(next_question([due], now + timedelta(days=4)), due)
        self.assertEqual(next_question([due, urgent], due.due), urgent)
        self.assertIsNone(next_question([Clarification("4", "कहाँ?", now,
                          snoozed_until=now + timedelta(hours=1))], now))

    @patch("memory.httpx.post")
    def test_embedding_batch(self, post):
        def fake(*args, **kw):
            texts = kw["json"]["input"]
            rows = [{"index": i, "embedding": [1, 0] if t.endswith(("भाता है", "पसंद होना", "अच्छा लगना")) else [0, 1]}
                    for i, t in enumerate(texts)]
            from unittest.mock import Mock
            response = Mock()
            response.json.return_value = {"data": rows[::-1]}
            return response
        post.side_effect = fake
        before = dict(CONCEPTS)
        self.assertEqual(suggest(["भाता है"], None)["भाता है"], "prefers")
        self.assertEqual(CONCEPTS, before)
        post.assert_called_once()


class Followups(unittest.TestCase):
    def setUp(self):
        from pending import PendingNotes
        self.notes = PendingNotes(":memory:")
        self.addCleanup(self.notes.db.close)
        self.now = datetime(2026, 12, 29, 12, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        claim = Result.model_validate(sample()).claims[0]
        for key, text in [("N", claim.evidence), ("C", "जाँच की रिपोर्ट ले जाना।"),
                          ("X", "निजी बात")]:
            self.notes.defer(key, text, claim.model_copy(update={"evidence": text}),
                             (self.now - timedelta(days=1)).isoformat(),
                             self.now.timestamp() + 3600, needs_resolution=True)

    def test_context_at_delivery(self):
        from memory import spoken_followup
        due = self.now + timedelta(hours=3)
        item = Clarification("N", "कहाँ जाना है?", due, context_ids=("C",), activity_at=due)
        _, output = spoken_followup([item], self.notes, self.now)
        self.assertIn("28 दिसंबर", output)
        self.assertIn("जाँच की रिपोर्ट", output)
        self.assertIn("वहाँ कल जाना है", output)
        self.assertIn("29 दिसंबर दोपहर 3 बजे", output)
        self.assertTrue(output.endswith(item.question))
        self.assertNotIn("निजी बात", output)
        self.notes.forget("C")
        self.assertNotIn("रिपोर्ट", spoken_followup([item], self.notes, self.now)[1])
        self.notes.forget("N")
        self.assertIsNone(spoken_followup([item], self.notes, self.now))

    def test_no_invented_time_or_stale_question(self):
        from memory import spoken_followup
        item = Clarification("N", "कहाँ जाना है?", self.now)
        self.assertNotIn("बजे", spoken_followup([item], self.notes, self.now)[1])
        self.assertIsNone(spoken_followup([item], self.notes, self.now + timedelta(hours=2)))
        self.notes.clarify("N", "घर", {"A": "घर"}, self.now.timestamp())
        self.assertIsNone(spoken_followup([item], self.notes, self.now))
