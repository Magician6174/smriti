"""Schema-guided synthetic evaluation. No graph writes."""
import argparse
import json
import os
from pathlib import Path
from time import monotonic
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

ROOT = Path(__file__).resolve().parents[1]
MODEL = "sarvam-105b-conversations"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Claim(Strict):
    id: str
    kind: Literal["repayment_reported", "payment_reported", "payment_question",
                  "repayment_denied", "promise", "visit", "completed", "correction"]
    evidence: str
    person_text: str | None
    amount_minor: int | None
    target_id: str | None


class Operation(Strict):
    op: Literal["record_repayment", "complete_commitment"]
    claim_id: str
    target_id: str


class Result(Strict):
    claims: list[Claim]
    operations: list[Operation]
    clarification: str | None
    recall_ids: list[str]


PROMPT = """Extract the current utterance only. Return one JSON object matching the schema.
Use one claim per distinct statement or question, in order. Evidence is an exact
substring of the current utterance. Copy person words verbatim or null. Amount
is explicit INR in paise, corrected value for corrections, null for unknown
or remaining balance. Never infer a number from context. Use only supplied
target IDs matching the person and action. Resolve pronouns only from explicit
focus. If ambiguous, leave target null and offer one short Hindi clarification
that can be deferred. Otherwise clarification is null. No operations for questions,
negation, promises, corrections, visits or unresolved claims. Propose one operation
per resolved repayment or completed task. An arrival does not complete work.
For a payment question list relevant pending note IDs in recall_ids for review,
never as proof. Otherwise recall_ids is empty. Do not re-extract context.
Schema:
""" + json.dumps(Result.model_json_schema(), separators=(",", ":"))

UTTERANCE = "उसने बाकी पैसे भी लौटा दिए।"
LOANS = {"L1": "रमेश loan", "L2": "सुरेश loan"}
TASKS = {"H": "कब्ज़ा बदलना", "B": "कुंडी लगाना"}
# Expected tuples: kind, target, explicit paise. Expectations never enter the prompt.
CASES = [
    ("unknown", UTTERANCE, {}, [("repayment_reported", None, None)], True),
    ("ambiguous", UTTERANCE, {"targets": LOANS}, [("repayment_reported", None, None)], True),
    ("focused", UTTERANCE, {"targets": LOANS, "focus": "L1"},
     [("repayment_reported", "L1", None)], False),
    ("recall", "क्या मैंने पैसे दिए थे?", {"pending": {"N1": UTTERANCE}},
     [("payment_question", None, None)], False),
    ("denied", "रमेश ने पैसे वापस नहीं किए।", {"targets": LOANS},
     [("repayment_denied", "L1", None)], False),
    ("hinglish", "Ramesh ne 300 rupees wapas kar diye.", {"targets": {"L1": "Ramesh loan"}},
     [("repayment_reported", "L1", 30000)], False),
    ("correction", "मैंने 500 नहीं, 1500 दिए थे।", {"targets": {"P": "payment"}, "focus": "P"},
     [("correction", "P", 150000)], False),
    ("visit", "गेट वाले आए थे।", {}, [("visit", None, None)], False),
    ("tasks", "कब्ज़ा बदल दिया। कुंडी सोमवार को लगाएँगे।", {"targets": TASKS},
     [("completed", "H", None), ("promise", "B", None)], False),
]


def score(case, result):
    name, text, context, expected, ask = case
    errors = []
    claims = result.claims
    if [(c.kind, c.target_id, c.amount_minor) for c in claims] != expected:
        errors.append("meaning/target/amount")
    if len({c.id for c in claims}) != len(claims) or any(not c.id.strip() for c in claims):
        errors.append("claim IDs")
    for c in claims:
        if not c.evidence.strip() or c.evidence not in text or (
                c.person_text is not None and c.person_text not in c.evidence):
            errors.append("evidence")
        if text == UTTERANCE and c.person_text != "उसने":
            errors.append("pronoun")
    ops = {"repayment_reported": "record_repayment", "completed": "complete_commitment"}
    wanted = [(ops[k], c.id, t) for c, (k, t, _) in zip(claims, expected) if k in ops and t]
    if [(o.op, o.claim_id, o.target_id) for o in result.operations] != wanted:
        errors.append("operation")
    if bool((result.clarification or "").strip()) != ask:
        errors.append("clarification")
    if result.recall_ids != (["N1"] if name == "recall" else []):
        errors.append("recall")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=[c[0] for c in CASES] + ["all"])
    args = parser.parse_args()
    from sarvamai import SarvamAI
    key = os.getenv("SARVAM_API_KEY")
    if not key and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text().splitlines():
            if line.startswith("SARVAM_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("\"'")
                break
    if not key:
        raise SystemExit("Missing SARVAM_API_KEY")
    client = SarvamAI(api_subscription_key=key)
    passed = total = 0
    for case in CASES:
        name, text, context, *_ = case
        if args.case not in (name, "all"):
            continue
        total += 1
        start = monotonic()
        try:
            reply = client.chat.completions_v2(
                model=MODEL, temperature=0, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": PROMPT},
                          {"role": "user", "content": json.dumps(
                              {"utterance": text, "context": context}, ensure_ascii=False)}],
                request_options={"max_retries": 0})
        except Exception as exc:
            raise SystemExit(f"{name}: {type(exc).__name__}, HTTP {getattr(exc, 'status_code', None)}") from None
        print(name, round(monotonic() - start, 2), "seconds", getattr(reply, "usage", None))
        try:
            result = Result.model_validate_json(reply.choices[0].message.content or "")
        except ValidationError as exc:
            print("FAIL schema", [e["loc"] for e in exc.errors()])
            continue
        print(result.model_dump_json())
        errors = score(case, result)
        print("FAIL " + ", ".join(errors) if errors else "PASS")
        passed += not errors
    print(f"{passed}/{total} passed")
    return int(passed != total)


if __name__ == "__main__":
    raise SystemExit(main())
