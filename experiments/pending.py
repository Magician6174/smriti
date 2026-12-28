"""Small local prototype for deferred clarification of synthetic repayments."""
import sqlite3


class PendingNotes:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS notes(
            id TEXT PRIMARY KEY, excerpt TEXT NOT NULL, captured_at TEXT NOT NULL,
            expires INTEGER NOT NULL, target TEXT, clarification TEXT)""")

    def defer(self, note_id, text, claim, captured_at, expires):
        if (claim.kind != "repayment_reported" or claim.target_id is not None
                or not claim.evidence.strip() or claim.evidence not in text):
            raise ValueError("Expected unresolved repayment evidence")
        with self.db:
            self.db.execute("INSERT INTO notes VALUES(?,?,?,?,NULL,NULL)",
                            (note_id, text, captured_at, expires))

    def pending(self, now):
        with self.db:
            self.db.execute("DELETE FROM notes WHERE expires <= ?", (now,))
            return dict(self.db.execute("SELECT id, excerpt FROM notes WHERE target IS NULL"))

    def recall(self, note_id, now):
        excerpt = self.pending(now).get(note_id)
        if not excerpt:
            return None
        return (f'आपने कहा था, “{excerpt}” मुझे नहीं पता कि किसने पैसे लौटाए। '
                'इससे यह पता नहीं चलता कि आपने भुगतान किया था। '
                'अगर याद हो तो बताइए, किसने पैसे लौटाए?')

    def clarify(self, note_id, answer, current_loans, now):
        """Only an explicit, unique name match can link a note. No ledger writes."""
        matches = [k for k, name in current_loans.items() if name == answer.strip()]
        if not answer.strip() or len(matches) != 1:
            return False
        with self.db:
            changed = self.db.execute("""UPDATE notes SET target=?, clarification=?
                WHERE id=? AND target IS NULL AND expires>?""",
                (matches[0], answer, note_id, now))
            return changed.rowcount == 1

    def forget(self, note_id):
        with self.db:
            self.db.execute("DELETE FROM notes WHERE id=?", (note_id,))
