"""Deterministic review helpers. No proposed match mutates a record."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import hypot, isfinite, sumprod
from types import MappingProxyType

import httpx


CONCEPTS = MappingProxyType({
    "located_at": ("स्थित होना", "रखा होना"),
    "prefers": ("पसंद होना", "अच्छा लगना"),
    "visited": ("मिलने आना", "भेंट करने आना"),
    "available": ("उपलब्ध होना", "मौजूद होना"),
    "completed": ("पूरा करना", "समाप्त करना"),
    "invited": ("निमंत्रण देना", "बुलावा देना"),
})


def rank(phrases, vectors):
    """Return a fixed retrieval label or None for each phrase."""
    unit = {}
    dimensions = set()
    for phrase, vector in vectors.items():
        norm = hypot(*vector)
        if not norm or not isfinite(norm):
            raise ValueError("invalid embedding")
        dimensions.add(len(vector))
        unit[phrase] = [v / norm for v in vector]
    if len(dimensions) != 1:
        raise ValueError("inconsistent embedding sizes")
    output = {}
    for p in phrases:
        # Require agreement between two independent reference expressions.
        neighbors = sorted(((sumprod(unit[p], unit[a]), concept)
                            for concept, aliases in CONCEPTS.items() for a in aliases),
                           reverse=True)
        first, second, third = neighbors[:3]
        candidate = first[1]
        left, right = CONCEPTS[candidate]
        cohesion = sumprod(unit[left], unit[right])
        # Experimental retrieval grouping only. Never change the vocabulary.
        consistent = (second[1] == candidate and second[0] > third[0]
                      and second[0] >= max(0, cohesion) - 1e-9)
        output[p] = next((k for k, pair in CONCEPTS.items() if p in pair),
                         candidate if consistent else None)
    return output


def suggest(phrases, key):
    aliases = [a for group in CONCEPTS.values() for a in group]
    texts = list(dict.fromkeys(aliases + list(phrases)))
    try:
        response = httpx.post(
            "https://api.sarvam.ai/v2/embeddings",
            headers={"api-subscription-key": key},
            json={"model": "embeddinggemma-2",
                  "input": ["task: sentence similarity | query: " + t for t in texts]},
            timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise SystemExit(f"Embedding request failed: {type(exc).__name__}") from None
    rows = sorted(response.json()["data"], key=lambda row: row["index"])
    if [r["index"] for r in rows] != list(range(len(texts))):
        raise ValueError("missing or duplicated embedding")
    return rank(phrases, {t: r["embedding"] for t, r in zip(texts, rows)})


@dataclass(frozen=True)
class Candidate:
    id: str
    label: str  # spoken description, never an internal key
    aliases: tuple[str, ...]
    topics: frozenset[str] = frozenset()


def resolve(mention, candidates, focus=None, topic=None):
    """Candidates are prefiltered by the caller. Conflicting clues leave a tie."""
    matched = [p for p in candidates if mention.text in (*p.aliases, p.label)]
    if not matched:
        if mention.text not in {"उसने", "वो", "वह", "उन्हें", "वहाँ", "उसको"}:
            return None, []  # new or unrecognized mention
        matched = list(candidates)
        if not focus and not topic:
            return None, matched
    narrowed = [p for p in matched if (not focus or p.id == focus)
                and (not topic or topic in p.topics)]
    if len(narrowed) == 1:
        return narrowed[0], []
    return None, narrowed or matched


@dataclass(frozen=True)
class Clarification:
    note_id: str
    question: str
    due: datetime | None = None
    consequential_now: bool = False
    needed: bool = True
    snoozed_until: datetime | None = None
    context_ids: tuple[str, ...] = ()  # related evidence in narrative order
    activity_at: datetime | None = None  # independently verified, never the prompt time


def choice_question(candidates):
    labels = list(dict.fromkeys(c.label for c in candidates))
    if len(labels) == len(candidates) == 2:
        return f"आपका मतलब {labels[0]} या {labels[1]}?"
    return "क्या आपको इसके बारे में कुछ और याद है?"


def next_question(items, now, lead=timedelta(days=1)):
    """Select at most one needed question. Undated notes can wait for recall."""
    eligible = [q for q in items if q.needed
                and (not q.snoozed_until or q.snoozed_until <= now)
                and (q.consequential_now or (q.due and q.due <= now + lead))]
    return min(eligible, key=lambda q: (not q.consequential_now, q.due or now), default=None)

_MONTHS = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()


def _day(dt, now):
    day = dt.astimezone(now.tzinfo) if dt.tzinfo else dt
    year = f" {day.year}" if day.year != now.year else ""
    return f"{day.day} {_MONTHS[day.month - 1]}{year}"


def spoken_followup(items, notes, now, lead=timedelta(days=1)):
    """Recheck live evidence at delivery. Only use explicitly linked context."""
    available = notes.pending(now.timestamp())
    item = next_question([i for i in items if i.note_id in available], now, lead)
    if item is None:
        return None
    parts = []
    for note_id in dict.fromkeys((*item.context_ids, item.note_id)):
        row = notes.evidence(note_id, now.timestamp())
        if row is None:
            if note_id == item.note_id:
                return None
            continue
        excerpt, captured = row
        when = _day(datetime.fromisoformat(captured), now)
        parts.append(f"{when} को आपने कहा था, “{excerpt}”")
    if item.activity_at is not None:
        dt = item.activity_at.astimezone(now.tzinfo)
        hour = dt.hour % 12 or 12
        period = ("रात" if dt.hour < 5 or dt.hour >= 20 else "सुबह" if dt.hour < 12
                  else "दोपहर" if dt.hour < 17 else "शाम")
        minutes = f":{dt.minute:02d}" if dt.minute else ""
        parts.append(f"कैलेंडर में इसका समय {_day(dt, now)} {period} {hour}{minutes} बजे है।")
    return item.note_id, " ".join([*parts, item.question])
