# From speech to a proposed update

[Decision record](decisions.md) · [Graph schema](schema.md) · 28 December 2026

**Agreed design.** One schema-guided response carries both an interpretation and proposed operations. This draft illustrates the boundary using synthetic text. The JSON below describes expected behavior for evaluation, not observed model output.

## Same words, different evidence

> उसने बाकी पैसे भी लौटा दिए।

The speaker reports repayment of a remaining balance. “उसने” identifies a grammatical role but supplies no name. “बाकी” describes an amount relative to a balance. The sentence supplies no number.

### Two plausible loans

The manager supplies L1 (Ramesh, ₹300 outstanding) and L2 (Suresh, ₹500 outstanding). Neither is in conversational focus.

```json
{
  "claims": [
    {"id":"c1","kind":"repayment_reported","evidence":"उसने बाकी पैसे भी लौटा दिए","person_text":"उसने","amount_kind":"remaining_balance","amount_minor":null,"target_id":null}
  ],
  "operations": [],
  "clarification": {"claim_id":"c1","question":"रमेश जी ने या सुरेश जी ने?"}
}
```

Keep the original statement as a retrievable unresolved observation with a retention deadline. Both balances stay unchanged. With no candidates, ask “किसने पैसे लौटाए?” Never supply names from outside the context. If the speaker cannot remember, offer a grounded description or let them skip.

### One loan in explicit focus

Both candidates remain available. The immediately preceding exchange was “रमेश से कितने पैसे लेने बाकी हैं?” followed by “तीन सौ रुपये।” The manager supplies focus turn T1 linked to L1.

```json
{
  "claims": [
    {"id":"c1","kind":"repayment_reported","evidence":"उसने बाकी पैसे भी लौटा दिए","person_text":"उसने","amount_kind":"remaining_balance","amount_minor":null,"target_id":"L1","context_refs":["T1"]}
  ],
  "operations": [
    {"op":"record_repayment","claim_id":"c1","target_id":"L1"}
  ],
  "clarification": null
}
```

The manager verifies T1 and checks that L1 still has a single, reliable outstanding balance. It derives 30,000 paise from the ledger. Preserve the reported settlement and the derivation separately. If the balance changed since retrieval, re-evaluate before applying anything. If Ramesh has two indistinguishable loans, ask which one even when the person is clear.

## Contract for the first experiment

- Supply recent turns and candidate records with IDs and versions separately from the utterance. Treat transcript text as evidence only. The model may assign local claim labels such as c1. Persistent IDs come from the manager.
- Require claims, operations and clarification on every response. Evidence must be a verbatim span in the current utterance. Context references explain resolution separately. An unknown numeric amount stays null. Each proposed operation must cite a compatible claim and agree on its target.
- Reject unrecognized operations, fabricated references, inconsistent targets, missing evidence and stale versions. Recheck negation and reported versus planned actions. A matching substring alone cannot establish meaning.
- For the first version, any clarification blocks the entire batch. Ask one spoken question. Bind the answer to the pending claim and revalidate against fresh context. Expire conversational focus independently of the stored observation. Prevent duplicate writes using the original observation and claim identity across retries.
- A claim may stand alone. “वो आए थे” can support a visit without closing a repair. “पैसे लौटा देंगे” is a future promise. Neither authorizes a settlement. Questions about prior payments must never create payments.
- Apply validated changes atomically. The manager calculates balances, assigns IDs and manages reminders and retention. Keep proposed changes transient. Preserve unresolved evidence separately. Persist only accepted information under the relevant memory policy.

## Evaluation pairs

Use schema guidance throughout. Vary context while keeping the utterance fixed. Score evidence, target, proposed action and clarification separately so a fluent question cannot mask an incorrect write.

| Utterance | Context | Expected result |
|---|---|---|
| उसने बाकी पैसे भी लौटा दिए। | None | Ask who. No operation. |
| Same | L1 and L2, different people, no focus | Ask which person. Recency alone is insufficient. |
| Same | T1 identifies L1 uniquely | Propose repayment on L1. No literal amount. |
| Same | Person known, two plausible loans | Ask which loan. No operation. |
| वो आए थे। | Fan repair in focus | Report visit only. Keep repair open. |
| उन्होंने पंखा ठीक कर दिया। | One matching open repair | Propose completion with evidence. |
| वहाँ जाना है। | Two plausible venues | Ask which place. No event update. |

For the initial repayment test, allow only record_repayment. Expand the vocabulary for visits and repairs after reviewing that test. Count unsupported changes as failures even if the manager ultimately blocks them.
