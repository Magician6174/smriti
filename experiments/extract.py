"""Hindi V3: describe speech without selecting records or proposing writes."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from hindi import CASES


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Mention(Strict):
    id: str = Field(min_length=1, description="Label unique to this mention within the utterance.")
    text: str = Field(min_length=1, description="Exact Hindi span including descriptive references or pronouns, for later identification.")
    type: Literal["person", "place", "object", "organization", "event", "group", "other", "unknown"] = Field(
        description="Broad referent class supported by the words. Unknown preserves ambiguity.")


class Argument(Strict):
    role: str = Field(min_length=1, description="Short semantic role in Hindi expressing how this detail participates.")
    text: str = Field(min_length=1, description="Verbatim wording of the detail, preserving inflection and attribution.")
    mention_id: str | None = Field(description="Local mention used by this role, or null for a literal detail.")


class Claim(Strict):
    id: str = Field(min_length=1, description="Utterance-local proposition label for traceability.")
    evidence: str = Field(min_length=1, description="Exact span of the utterance supporting this proposition.")
    intent: Literal["statement", "question", "request", "correction"] = Field(
        description="Communicative purpose of the speaker.")
    predicate: str = Field(min_length=1, description="Short Hindi base expression for the action, relation or state. Polarity is separate.")
    arguments: list[Argument] = Field(description="Participants and other details with their semantic roles.")
    polarity: Literal["positive", "negative"] = Field(description="Affirmation or negation of the predicate.")
    modality: Literal["asserted", "uncertain", "conditional", "intended", "unknown"] = Field(
        description="Speaker's stance, preserving uncertainty, conditions and intention.")
    time: Literal["past", "present", "future", "unspecified"] = Field(
        description="When this applies relative to speaking time.")
    time_text: str | None = Field(description="Verbatim temporal wording for later date resolution, or null if absent.")


class Result(Strict):
    mentions: list[Mention] = Field(description="Explicit entity mentions. Each occurrence can refer to a different entity.")
    claims: list[Claim] = Field(description="Separate propositions in spoken order, each grounded in the utterance.")

    @model_validator(mode="after")
    def references(self):
        ids = {m.id: m.text for m in self.mentions}
        if len(ids) != len(self.mentions) or len({c.id for c in self.claims}) != len(self.claims):
            raise ValueError("duplicate local ID")
        for c in self.claims:
            for a in c.arguments:
                if a.mention_id is not None and (a.mention_id not in ids or ids[a.mention_id] not in a.text):
                    raise ValueError("unmatched mention reference")
        return self

    def grounding_errors(self, text):
        spans = [m.text for m in self.mentions]
        for c in self.claims:
            spans.extend([c.evidence, *(a.text for a in c.arguments)])
            if c.time_text is not None:
                spans.append(c.time_text)
        return [s for s in spans if not s or s not in text]


PROMPT = """Smriti is a personal memory companion. Interpret this Hindi utterance
as spoken evidence. Use Hindi for free text and the schema labels for enums.
Return one JSON object following the field definitions. Empty lists mean no items.
""" + json.dumps(Result.model_json_schema(), separators=(",", ":"))


def key():
    value = os.getenv("SARVAM_API_KEY")
    path = Path(__file__).resolve().parents[1] / ".env"
    if not value and path.exists():
        for line in path.read_text().splitlines():
            if line.startswith("SARVAM_API_KEY="):
                value = line.split("=", 1)[1].strip().strip("\"'")
                break
    if not value:
        raise SystemExit("Missing SARVAM_API_KEY")
    return value


def score(case, result):
    errors = []
    if result.grounding_errors(case.text):
        errors.append("unsupported evidence")
    if len(result.claims) != len(case.expected):
        errors.append("claim count")
    for i, (claim, expected) in enumerate(zip(result.claims, case.expected)):
        errors.extend(f"{i}: {k}" for k, v in expected.items() if getattr(claim, k) != v)
    linked = {a.mention_id for c in result.claims for a in c.arguments}
    for word in case.mentions:
        if not any(m.id in linked and word in m.text for m in result.mentions):
            errors.append("missing linked mention " + word)
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=list(CASES) + ["all", "sample"])
    parser.add_argument("--embeddings", action="store_true", help="Group evidence under fixed concepts in one extra request")
    parser.add_argument("--store", type=Path, help="Append synthetic results to a local SQLite file")
    args = parser.parse_args()
    from sarvamai import SarvamAI
    token = key()
    client = SarvamAI(api_subscription_key=token)
    names = list(CASES) if args.case == "all" else list(CASES)[:4] if args.case == "sample" else [args.case]
    records = []
    passed = 0
    for name in names:
        case = CASES[name]
        start = monotonic()
        try:
            reply = client.chat.completions_v2(
                model="sarvam-105b-conversations", temperature=0, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": PROMPT},
                          {"role": "user", "content": json.dumps({"utterance": case.text}, ensure_ascii=False)}],
                request_options={"max_retries": 0})
        except Exception as exc:
            raise SystemExit(f"{name}: {type(exc).__name__}, HTTP {getattr(exc, 'status_code', None)}") from None
        print(name, round(monotonic() - start, 2), "seconds", getattr(reply, "usage", None))
        raw = reply.choices[0].message.content or ""
        print(raw)
        try:
            result = Result.model_validate_json(raw)
        except ValidationError as exc:
            print("FAIL schema", [(e["loc"], e["type"]) for e in exc.errors()])
            continue
        errors = score(case, result)
        print("FAIL " + ", ".join(errors) if errors else "PASS")
        passed += not errors
        if not result.grounding_errors(case.text):
            records.append((name, case.text, result, datetime.now(timezone.utc)))
    print(f"{passed}/{len(names)} passed")
    labels = {}
    if args.embeddings and records:
        from memory import suggest
        labels = suggest([c.evidence for _, _, result, _ in records for c in result.claims], token)
        print("Retrieval hints only", labels)
    if args.store:
        from graph import Graph
        with Graph(args.store) as graph:
            for name, text, result, captured in records:
                print("Saved", name, graph.capture(name, text, result, captured, labels))
    return int(passed != len(names))


if __name__ == "__main__":
    raise SystemExit(main())
