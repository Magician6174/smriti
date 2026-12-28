# Hindi extraction V3

[Run the experiments](../experiments/README.md) · [Current fields](../experiments/extract.py)

1. **Extract.** A mention has a local ID, verbatim text and broad type. Claims carry supporting words, intent, a Hindi predicate, participants and details, polarity, modality and time. Arguments can link to a mention. Store “डालने” as evidence even if the base predicate is “डालना”. No persistent identity or state change is assigned here.
2. **Normalize for retrieval.** Compare the full evidence span with two Hindi reference expressions for each of six fixed concepts using [EmbeddingGemma 2](https://docs.sarvam.ai/api/token-factory/models/embeddinggemma-2). An exact reference expression maps directly. Otherwise both closest references must belong to the same concept, beat alternatives without a tie, and each match at least as well as the pair matches each other. This experimental rule can abstain or misclassify. It does not establish equivalence. Store unmatched claims with a null concept and keep their original words searchable. Never infer identity, completion or polarity from similarity.
3. **Resolve.** Look up candidate entities independently of concepts. Two people called रमेश can share a label. Compare the active topic and explicit conversation focus. Conflicting evidence leaves the reference open. The experimental helper takes a prefiltered candidate set and exact aliases. Frequency of recorded contact cannot establish identity. Never read internal IDs aloud.
4. **Assess consequences.** Missing optional detail requires no question. Keep uncertainty in the claim. If an unresolved detail affects a future task, offer a single question near the deadline. The helper uses a configurable 24-hour lead for demonstration. Prioritize consequential decisions that cannot wait. Respect snoozes and leave skipped observations available under retention rules.
5. **Manage memory.** Recheck evidence, scope and current state before any persistent change. A visit need not complete a job. The prototype links a confirmed answer to a pending note only. Full state transitions remain future work.

## Historical V2

[Run the experiment](../experiments/README.md) · [Field definitions](../experiments/extract_v2.py) · [Decisions](decisions.md)

The model receives Smriti's purpose, the meaning of each field, the utterance and available context. It sees no example answers, task-specific instructions or evaluation labels. This is an interpretation layer before graph validation.

| Field | Purpose |
|---|---|
| claims | Separate propositions so one conversation can introduce several independent memories. |
| id, evidence | Give each proposition a local handle and a verbatim source span. |
| intent | Distinguish a statement, question, request or correction. |
| predicate | Express the action, relation or state in open vocabulary. |
| arguments | Retain each explicit mention as text and describe its semantic role. This includes quantities, unnamed people and places. |
| polarity, modality | Separate negation from uncertainty, conditions and intentions. |
| time, time_text | Separate the relative time of a proposition from the expression needed for date resolution. |
| target_id | Link a claim to an existing record when supported. A missing link may mean new information or unresolved identity. |
| unresolved | Record the missing details that matter even if no question is asked now. |
| operations | Propose a lifecycle change by op and claim_id. The linked claim carries the target and evidence. |
| clarification | Offer a short optional question for the user. |
| recall_ids | Select existing records or unresolved notes relevant to retrieval. |

Open predicate and role names are proposals. They do not add new graph types automatically. The manager must validate evidence, permissions, target identity and current state before applying any change. Destructive proposals require particular scrutiny. No operations execute in this experiment.

## Evaluation history

The initial nine-case V1 run passed five strict checks. Two responses omitted a link despite recognizing the meaning, one missed the future action and one failed schema validation. A visit also passed despite dropping a descriptive reference. V2 keeps those scenarios alongside nonfinancial cases and reports field-level mismatches. The original V1 score is historical, not a directly comparable benchmark.
