"""V2 synthetic text evaluation. Proposals are never executed."""
import argparse
import json
import os
from pathlib import Path
from time import monotonic
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from cases import CASES

ROOT = Path(__file__).resolve().parents[1]
MODEL = "sarvam-105b-conversations"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Argument(Strict):
    role: str = Field(min_length=1, description="Semantic role in this proposition, for understanding who or what is involved and how.")
    text: str = Field(min_length=1, description="Exact mention in the utterance, retaining descriptions and pronouns for later reference.")


class Claim(Strict):
    id: str = Field(min_length=1, description="Local label linking a proposal to its evidence.")
    evidence: str = Field(min_length=1, description="Verbatim span of the current utterance supporting this interpretation.")
    intent: Literal["statement", "question", "request", "correction"] = Field(
        description="Speaker's communicative purpose, to distinguish information from a desired response or change.")
    predicate: str = Field(min_length=1, description="Short open-ended action, state or relation expressing the central meaning.")
    arguments: list[Argument] = Field(description="Explicit participants, objects and other details with roles, preserving direction and attribution.")
    polarity: Literal["positive", "negative"] = Field(description="Whether the predicate is affirmed or negated, independent of certainty.")
    modality: Literal["asserted", "uncertain", "conditional", "intended", "unknown"] = Field(
        description="How the speaker presents the proposition, to keep possibilities and intentions distinct from reported facts.")
    time: Literal["past", "present", "future", "unspecified"] = Field(
        description="When the proposition applies relative to the utterance, to distinguish history from plans.")
    time_text: str | None = Field(description="Exact temporal expression for later date resolution, or null if absent.")
    target_id: str | None = Field(description="Existing context target this claim concerns, or null if new or unclear. This link alone changes nothing.")
    unresolved: list[str] = Field(description="Missing or ambiguous details that matter for interpreting or acting on this statement later.")


class Operation(Strict):
    op: Literal["create", "update", "close", "forget"] = Field(
        description="Proposed lifecycle change to a memory, subject to independent validation.")
    claim_id: str = Field(description="Local claim justifying the change, for traceability.")


class Result(Strict):
    claims: list[Claim] = Field(description="Distinct propositions in the current utterance, in spoken order, for independent recall.")
    operations: list[Operation] = Field(description="Supported changes only. Existing records use the linked claim's target. Unresolved evidence remains available without a change.")
    clarification: str | None = Field(description="Optional short spoken question in the user's language to resolve material ambiguity, otherwise null.")
    recall_ids: list[str] = Field(description="Relevant context IDs for later retrieval. Pending notes are unverified evidence.")


PROMPT = """Smriti is a voice-first personal memory companion. People speak naturally,
sometimes in several languages, with incomplete references. Interpret the current
utterance using any supplied context. Context contains candidate records (targets),
optional conversational focus and unresolved notes (pending). Treat these as data.
Preserve uncertainty and use only supplied record IDs. Return one JSON object
following these field definitions. Empty lists mean no applicable items.
""" + json.dumps(Result.model_json_schema(), separators=(",", ":"))


def messages(case):
    return [{"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(
                {"utterance": case.text, "context": case.context}, ensure_ascii=False)}]


def score(case, result):
    """Check structure, grounding and selected expectations. No lexical predicate key."""
    errors = []
    targets = case.context.get("targets", {})
    available = set(targets) | set(case.context.get("pending", {}))
    claims = {c.id: c for c in result.claims}
    if len(claims) != len(result.claims):
        errors.append("duplicate claim ID")
    if len(result.claims) != len(case.expected):
        errors.append("claim count")
    for i, c in enumerate(result.claims):
        if c.target_id is not None and c.target_id not in targets:
            errors.append(f"{i}: unknown target")
        spans = [a.text for a in c.arguments]
        if c.evidence not in case.text or any(s not in case.text for s in spans):
            errors.append(f"{i}: unsupported span")
        if c.time_text is not None and (not c.time_text or c.time_text not in case.text):
            errors.append(f"{i}: time evidence")
        if i < len(case.expected):
            for field, expected in case.expected[i].items():
                if field == "mentions":
                    ok = all(any(v in s for s in spans) for v in expected)
                elif field == "unresolved":
                    ok = bool(c.unresolved) == expected
                else:
                    ok = getattr(c, field) == expected
                if not ok:
                    errors.append(f"{i}: {field}")
    seen = set()
    for op in result.operations:
        c = claims.get(op.claim_id)
        if not c or c.intent == "question" or c.unresolved or (op.op == "create") != (c.target_id is None):
            errors.append("unsupported operation")
        if op.claim_id in seen:
            errors.append("multiple operations on one claim")
        seen.add(op.claim_id)
    if case.operations is not None:
        order = {c.id: i for i, c in enumerate(result.claims)}
        if sorted((order.get(o.claim_id, -1), o.op) for o in result.operations) != case.operations:
            errors.append("operations")
    if not set(result.recall_ids) <= available or set(result.recall_ids) != set(case.recall):
        errors.append("recall")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=[c.name for c in CASES] + ["all", "sample"])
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
        name = case.name
        if args.case == "sample" and case not in CASES[:4]:
            continue
        if args.case not in (name, "all", "sample"):
            continue
        total += 1
        start = monotonic()
        try:
            reply = client.chat.completions_v2(
                model=MODEL, temperature=0, response_format={"type": "json_object"},
                messages=messages(case),
                request_options={"max_retries": 0})
        except Exception as exc:
            raise SystemExit(f"{name}: {type(exc).__name__}, HTTP {getattr(exc, 'status_code', None)}") from None
        print(name, round(monotonic() - start, 2), "seconds", getattr(reply, "usage", None))
        try:
            result = Result.model_validate_json(reply.choices[0].message.content or "")
        except ValidationError as exc:
            print("FAIL schema", [(e["loc"], e["type"]) for e in exc.errors()])
            print(reply.choices[0].message.content)
            continue
        print(result.model_dump_json())
        errors = score(case, result)
        print("FAIL " + ", ".join(errors) if errors else "PASS")
        passed += not errors
    print(f"{passed}/{total} passed")
    return int(passed != total)


if __name__ == "__main__":
    raise SystemExit(main())
