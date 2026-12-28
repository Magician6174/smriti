# General extraction V2

[Run the experiment](../experiments/README.md) · [Field definitions](../experiments/extract.py) · [Decisions](decisions.md)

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
