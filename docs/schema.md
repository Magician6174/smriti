# Smriti memory schema V0.1

[Decisions](decisions.md) · [Architecture](memory.md) · [Worked graph](gate.json)

**Draft for review.** This is a logical contract for a single user's graph. The proposed field names and rules below are independent of storage and model provider. All examples are synthetic.

## What changed on Friday?

“वो शुक्रवार को आएँगे” predicts a visit. “वो आए थे” reports a visit. “उन्होंने कब्ज़ा बदल दिया” completes one item. None of these establishes that the entire gate repair is finished. To answer “अब क्या बाकी है?”, Smriti needs a stable job, a scope, and evidence about each part.

The [worked graph](gate.json) ends with a completed hinge, a latch moved from Saturday to Monday, and a ₹2,000 advance. Reminder times are illustrative proposals. The supported answer is “कब्ज़ा बदल गया है। कुंडी सोमवार को लगनी है। आपने दो हज़ार रुपये एडवांस दिए थे। कुल रकम मुझे मालूम नहीं है।”

## Node contract

IDs are opaque and unique across node types. Each row below adds required fields to id and type. A question mark means optional. Lists use brackets. Reference fields encode directed edges. Missing values mean unknown. An empty list means no recorded items. Never use zero for an unknown price.

| Type | Fields | Meaning |
|---|---|---|
| Memory | title, retention, expires_at? | One independently retrievable topic. Retention is temporary, until_resolved or keep. |
| Entity | kind, label, aliases? | Person, place, object or organization. A role description is sufficient. |
| Observation | source, captured_at?, recorded_at, speaker?, text | Minimal evidence excerpt from voice, consented_call or correction. Speaker references a person. |
| Assertion | memory, subject, predicate, value, basis, evidence[], depends_on[]?, replaces?, valid_from?, valid_until?, tentative? | One supported proposition. Basis is reported, inferred or derived. |
| Event | memory, kind, participants[], evidence[], occurred_at? | Payment, visit, invitation, appointment or interaction. Each participant has entity and role. Details live in assertions. |
| Commitment | memory, action, evidence[], actor?, parent?, scope, condition?, recurrence? | A stable unit of work. Scope is single, partial, complete or unknown. Actor and parent may be unknown. |
| Reminder | memory, target, trigger_at, state, schedule_claim? | One prompt for a commitment or event. State is proposed, scheduled, stopped or fired. |
| AssistantAction | reminder, channel, outcome, at, evidence? | One observed attempt, device report or user response. Channel is notification, vibration or voice. |

Times are ISO 8601 with UTC offset for instants. Use a calendar date for day precision. Resolve relative dates against captured_at in the speaker's local timezone. Keep original language in the observation. recorded_at is ingestion time. For an imported clip with no reliable date, preserve “कल” unresolved. Never schedule from the upload date alone. Treat validity as [start, end), with absent bounds unknown.

## Controlled relationships and values

Each assertion belongs to exactly one memory. A subject is an entity or a same-memory event or commitment. The following initial predicates constrain the value. Entity references use an object with an entity field. Scalar values are literal.

| Predicate | Subject → value | Constraint |
|---|---|---|
| relationship | person → {entity, role} | Other person and approved role such as neighbour, daughter, father or shopkeeper. Count distinct recorded interactions separately. |
| home, location | person or object → place reference | Home requires explicit evidence. Location is last reported, with uncertainty preserved. |
| preference | person → text | Preserve whose preference it is. |
| amount | payment → {minor, currency} | Positive integer paise and INR. Require one payer and one recipient for a directed transfer. |
| applies_to | payment → {commitment, purpose} | Same-memory job. Purpose is advance, settlement, repayment or unspecified. |
| date | commitment or event → date | A due or planned day. A visit date does not imply a completion deadline. |
| status | commitment → enum | requested, promised, open, partial, done or cancelled. Absence means unknown. |
| attendance | invitation → enum | invited, accepted, declined or attended. Preserve attendee roles on the event. |
| availability | person → boolean | Bound a statement such as “आज नहीं” to the relevant interval. |

A commitment's actor is the responsible person. For personal goals it is the user. For an unaccepted request, record the intended actor and requested status. A condition stays attached to its commitment. Recurrence is stored as source text until validated. Do not generate occurrences automatically in V0.1.

Event and commitment nodes identify the subject. Require a supported assertion before treating details as established. Events and commitments cite their originating observations directly. When an actor or participant needs correction, retain the old binding in revision history with the supporting observation.

## Write rules

1. **Resolve references.** Match the current topic, roles, times and aliases. For “वो कल आएँगे” with two possible workers, ask “गेट वाले या पंखे वाले?” Save only an unresolved observation until clarified. No inferred identity, new reminder or change to either job. Keep model suggestions for unknown predicates out of the active graph pending developer review.
2. **Validate evidence.** Each assertion cites at least one existing observation. Derived claims also cite their input assertions. Preserve negation and tentative wording. A guessed amount, person or completion cannot drive an update. Replaying the same source segment and claim must be idempotent.
3. **Revise atomically.** A replacement must share memory, subject and predicate with the prior claim. Require the prior claim to be current. Reject cycles. Preserve unrelated parallel facts, such as two neighbours. If two incompatible claims lack an explicit correction, flag the conflict and ask. Never pick solely by ingestion order.
4. **Compute progress.** Parent links form a forest within a memory. A leaf can close on explicit confirmation. Roll up completion only for a fully enumerated scope with every required child done. If the user confirms the whole job despite a known open child, clarify that conflict. Unknown scope permits direct whole-job confirmation when no child conflicts. Cancellation is distinct from success.
5. **Schedule safely.** Stop obsolete prompts in the same update as a changed date or completion. Deduplicate by target, schedule revision and trigger time. Recheck current state before delivery. A date alone cannot supply an agreed hour. A proposed prompt requires a configured delivery preference or user confirmation.
6. **Log only observable actions.** Allowed outcomes are attempted, device_reported, failed, acknowledged and deferred. Acknowledgement and deferral require user evidence. Neither implies task completion. Retain only relevant actions for a limited period.
7. **Forget selectively.** Stop reminders, remove associated actions and claims, invalidate dependent results, and purge indexes and caches. Preserve shared entities and unrelated memories. For shared audio or text, keep independently supported excerpts only. If separation is unsafe, explain the conflict before deleting unrelated evidence. Recompute balances only from surviving evidence.

## Manual scenario review

| Input or change | Required result |
|---|---|
| “शुक्रवार को आएँगे” then “आए थे” | Record a visit. Repair remains unresolved. |
| “एडवांस दिया है” with no list of work | Ask “क्या-क्या काम तय हुआ था?” Allow the user to skip. |
| “काम हो गया, पैसे देने बाकी हैं” | Close work, keep a separate personal payment commitment. No payment event yet. |
| “कुंडी शनिवार नहीं, सोमवार को लगेगी” | Replace one date. Keep the latch ID and hinge result. |
| “वहाँ जाना है” with two possible venues | Clarify using grounded places. No destination chosen yet. |
| “शायद चाबी गाड़ी में है” | Return a tentative location. Do not overwrite a confirmed fact as certain. |
| Invitation for the whole family | Preserve invitees. Attendance, acceptance and permission to share remain unknown. |
| “मेरा घर कहाँ है?” without a confirmed address | Explain the gap. Frequent visits cannot establish home. |
| Errand and loan in one clip, errand expires | Remove errand details and retain only independently supported loan evidence. |

## Review before extraction

The main open choice is how much clarification to request at capture time. By default, ask one short question when ambiguity would change a person, amount, date or action. Let the user skip. Defer optional detail to a natural follow-up. The next experiment should score both correct updates and correct decisions to leave the graph unchanged.
