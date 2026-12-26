# Memory and architecture

[Smriti](../README.md) · Design discussion · 26 December 2026

## Working model

Use a temporal knowledge graph to represent evolving memories. Each memory has its own node. Commitments keep their identity through revisions. See the [decision record](decisions.md) for examples. Field names, storage choices and retention defaults remain proposals.

A conversation provides observations. Observations can describe events, create obligations or correct earlier claims. A question about the present should use the latest supported state. A question about the past should use evidence from the relevant period, subject to deletion.

## An evolving loan

| Recorded on | Fictional observation | Resulting state |
|---|---|---|
| Dec 26 | मैंने रमेश को 500 रुपये उधार दिए हैं। | User lent Ramesh ₹500. ₹500 outstanding. |
| Dec 28 | रमेश ने 200 रुपये वापस कर दिए। | Link a repayment to the same loan. ₹300 outstanding. |
| Dec 30 | रमेश ने बाकी पैसे भी लौटा दिए। | Settlement reported. ₹300 final repayment inferred from the balance, assuming a single matching loan and no other adjustments. |

If multiple loans match, ask which loan the user meant before applying the repayment. If the user instead says “मैंने 500 नहीं, 1500 रुपये दिए थे”, revise the original amount and recompute the balance. Do not create a second loan.

~~~mermaid
graph LR
    User -->|lent| Loan
    Loan -->|borrower| Ramesh
    Loan -->|supported by| Note26
    Payment28 -->|reduces| Loan
    Payment28 -->|supported by| Note28
    Settlement30 -->|closes| Loan
    Settlement30 -->|supported by| Note30
    CheckIn -->|concerns| Loan
~~~

## Proposed representation

| Record | Information to preserve |
|---|---|
| Memory | Stable identity for a topic or episode, linked observations, scope and retention |
| Relationship | Participants, role, validity period and evidence. Track interaction frequency separately |
| Assistant action | Linked reminder, channel, timestamp, observed result and optional acknowledgement |
| Evidence | Source, recording time, transcript excerpt, speaker if known, consent and optional audio reference |
| Entity | Person, place or object with aliases and unresolved identity candidates |
| Event or claim | Participants, roles, amount or other attributes, event time, evidence and whether reported or inferred |
| Commitment | Responsible party, expected action, due window, current outcome and linked observations |
| Reminder | Trigger time, linked commitment, delivery history, snooze and retry limits |
| Retention policy | Expiry trigger, grace period, user override and deletion scope |

Keep recording time separate from event time. Resolve relative expressions against the original conversation time and timezone. Preserve the original words. For a recording made on Saturday, December 26, 2026, the upcoming Friday is January 1, 2027. An import timestamp alone cannot establish what “शुक्रवार” meant. Use tense and context for “कल” and ask when the distinction matters.

Link revisions to the same commitment. Supersede an earlier claim or schedule when it changes. Preserve earlier evidence until retention or deletion requires removal. Track three independent dimensions.

- **Outcome** can be pending, partially fulfilled, reported complete, uncertain or cancelled.
- **Reminder delivery** can be scheduled, delivered, snoozed, failed or stopped.
- **Retention** can be active, in a grace period or exempt from automatic expiry. Permanent deletion removes the content.

## Memory operations

1. **Form.** Extract claims and supporting spans. Separate an actual payment from a planned payment and a caller's promise from the user's obligation.
2. **Consolidate.** Match people and commitments using aliases, timing and context. Avoid merging two people solely because both are called शर्मा जी. Detect duplicate recording imports.
3. **Revise.** Apply corrections and rescheduling to the identified obligation. Recalculate derived values and retire obsolete reminders.
4. **Retrieve.** Find relevant entities, traverse linked events and inspect supporting evidence. Answer briefly in the user's language. If evidence conflicts, explain the uncertainty or ask one focused question.
5. **Prioritize.** Rank by urgency, importance, context and recency. Keep old unresolved obligations eligible for reminders even if rarely accessed.
6. **Forget.** Enforce retention rules independently of retrieval ranking. Cancel reminders and remove affected evidence, derived claims, search entries and cached responses. Verify deletion through repeat queries.

## Retention proposals

- Stop reminders immediately on completion. Allow short-lived errands to expire after a configurable recovery period.
- Let invitations expire after the event and any useful follow-up. A passed event date does not prove attendance.
- Preserve outstanding work and debts until resolved or explicitly forgotten. Allow separate retention of a payment record after a repair is complete.
- Respect explicit deletion and retention choices. Explain what will be affected before deleting an ambiguous or shared source.

**Shared evidence is the hardest deletion case.** A voice note may contain a grocery errand and an outstanding loan. Removing the errand node leaves its words in the source. Explore storing independently deletable transcript excerpts and discarding raw audio after processing by default. If a shared source cannot be safely separated, explain the trade-off and ask before deleting unrelated evidence. Test deletion across local copies, provider retention and backups before promising complete erasure.

## Proposed system boundaries

~~~mermaid
flowchart TD
    Input[Voice note or consented call import] --> STT[Saaras transcription]
    STT --> Extract[Sarvam LLM intent and claims]
    Extract --> Validate[Validate evidence, roles and dates]
    Validate --> Manager[Memory manager]
    Manager <--> Graph[(Temporal knowledge graph)]
    Manager --> Recall[Grounded recall]
    Manager --> Scheduler[Persistent reminder scheduler]
    Scheduler --> Notify[Phone notification]
    Notify -->|user opens| Recall
    Recall --> TTS[Bulbul spoken response]
    Manager --> Retention[Retention checks]
    Retention -->|remove expired content| Graph
~~~

A Python service using FastAPI and Pydantic is the proposed starting point. Keep API credentials on the server. Explain cloud processing before capture or upload. Use the [Sarvam API documentation](https://docs.sarvam.ai/api/getting-started/welcome) to validate model access, structured extraction, mixed-language transcription and speech output with synthetic fixtures.

The application should own arithmetic, validation, scheduling and deletion. The LLM proposes interpretations. A suggested Friday follow-up is distinct from an explicit user instruction or an agreed visit time.

## Decisions still open

1. Compare Neo4j and SQLite with node and edge tables using the loan timeline, correction and shared-source deletion tests. Neo4j offers Cypher and graph visualization. SQLite offers simpler embedded deployment. Consider NetworkX for exploratory analysis. Defer embeddings until retrieval tests identify a need.
2. Decide which facts require immediate spoken confirmation, especially ambiguous speaker roles, names, dates and amounts.
3. Choose grace periods, raw audio handling and recovery behavior. Decide how to handle a deletion that invalidates a derived balance.
4. Verify notifications on the target locked phone, including after a restart. If web delivery is insufficient, evaluate a small Android client. Disclose any foreground-only demo limitation.
