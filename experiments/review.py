"""Offline handoff from validated V3 output to a deferred, ID-free question."""
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from pathlib import Path

from extract import Result, score
from hindi import CASES
from memory import Candidate, Clarification, choice_question, next_question, resolve
from pending import PendingNotes


def demo():
    case = CASES["place"]
    # Synthetic extraction fixture. No network or model output needed.
    result = Result.model_validate(dict(
        mentions=[dict(id="m1", type="place", text="वहाँ")],
        claims=[dict(id="c1", evidence=case.text, intent="statement",
                     predicate="जाना", arguments=[dict(role="स्थान", text="वहाँ", mention_id="m1")],
                     polarity="positive", modality="intended", time="future", time_text="कल")]))
    if score(case, result):
        raise ValueError("Unverified example")
    candidates = [Candidate("A", "क्लिनिक", ()), Candidate("B", "शादी का हॉल", ())]
    chosen, options = resolve(result.mentions[0], candidates)
    if chosen or not options:
        raise ValueError("Expected ambiguous destination")
    now = datetime(2026, 12, 28, 9, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    # Scenario supplies a known appointment time from a calendar.
    due = now + timedelta(hours=30)
    item = Clarification("N1", choice_question(options), due)
    with TemporaryDirectory() as tmp:
        notes = PendingNotes(Path(tmp) / "notes.db")
        try:
            notes.defer(item.note_id, case.text, result.claims[0], now.isoformat(),
                        int((due + timedelta(days=1)).timestamp()), needs_resolution=True)
            print(notes.recall(item.note_id, now.timestamp()))
            if next_question([item], now) is None:
                print("अभी कोई सवाल नहीं।")
            question = next_question([item], now + timedelta(hours=6))
            if question:
                print(question.question)
                answer = "क्लिनिक"
                print(answer)
                if notes.clarify(item.note_id, answer, {p.id: p.label for p in options}, (now + timedelta(hours=6)).timestamp()):
                    print("जगह की पुष्टि हो गई।")
        finally:
            notes.db.close()


if __name__ == "__main__":
    demo()
