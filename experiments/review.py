"""Offline handoff from validated V3 output to a deferred, ID-free question."""
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from pathlib import Path

from extract import Result, score
from hindi import CASES
from memory import Candidate, Clarification, resolve, spoken_followup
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
    item = Clarification("N1", f"आपको कहाँ जाना है, {options[0].label} या {options[1].label}?",
                         due, activity_at=due)
    with TemporaryDirectory() as tmp:
        notes = PendingNotes(Path(tmp) / "notes.db")
        try:
            notes.defer(item.note_id, case.text, result.claims[0], now.isoformat(),
                        int((due + timedelta(days=1)).timestamp()), needs_resolution=True)
            if spoken_followup([item], notes, now) is None:
                print("अभी कोई सवाल नहीं।")
            later = due - timedelta(hours=3)
            prompt = spoken_followup([item], notes, later)
            if prompt:
                note_id, spoken = prompt
                print(spoken)
                answer = "क्लिनिक"
                print(answer)
                if notes.clarify(note_id, answer, {p.id: p.label for p in options}, later.timestamp()):
                    print("जगह की पुष्टि हो गई।")
        finally:
            notes.db.close()


if __name__ == "__main__":
    demo()
