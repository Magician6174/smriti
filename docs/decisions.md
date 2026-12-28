# Smriti design conversation · 26 December 2026

[Project overview](../README.md) · [Memory architecture](memory.md) · [Demo plan](product.md)

This is a summary of the discussion in order, with fictional examples. It records decisions and their rationale. The dialogues illustrate intended behavior.

## How the scope evolved

1. **What if the person forgets before they can record a summary?** Support both intentional notes and existing consented call recordings. Manual import leaves a capture gap. Start with a mobile web interface, spoken Hindi, English and Hinglish, and proactive notifications. Test delivery on a locked phone.
2. **What should Smriti forget?** Completing a short errand stops its reminders and starts its retention policy. A payment from the same conversation may need to survive. Keep explicit voice controls for remembering and forgetting. Agree on expiry periods after testing.
3. **How can Smriti know what actually happened?** Ask about outcomes. A reminder, a promise and a reported completion provide different evidence. Keep medication adherence outside the MVP because a person can take a dose and forget to record it.
4. **Can memories evolve?** Adopt a temporal knowledge graph. The team chose to model relationships explicitly even though this adds complexity. Database selection remains open.
5. **What have we verified?** The user ran the Sarvam SDK locally with sarvam-105b-conversations and reported “नमस्ते (Namaste)”. This checks basic chat access. The agreed sequence is ontology design, structured extraction experiments, then Saaras speech experiments.
6. **How general should the design be?** Keep a general personal memory model and a small first set of workflows. The model must support people, personal facts, goals and the assistant's own actions alongside payments.

## Decisions on the graph

| Question | Decision and reason |
|---|---|
| What identifies a memory? | Give each memory a first-class node so the user can revisit or forget a particular topic. One recording can support several memories. Several observations can update one memory. |
| What changes when Friday moves to Sunday? | Keep one commitment ID. Record a new schedule revision, retain the earlier evidence while permitted and cancel the old reminder. A separately promised visit can have its own event. |
| Who defines new relationships? | Use a controlled, extensible vocabulary. The LLM can suggest missing concepts for developer review. Only approved types drive reasoning and actions. Automatic adoption is future work. |
| Does a familiar person need a name? | Allow descriptions such as “पंखे वाले”. Keep a person's role, relationship and interaction frequency separate. A regular shopkeeper and a one-time shopkeeper share a role. Frequency alone cannot establish identity or closeness. |
| Where do personal goals belong? | A self-directed goal can be a commitment with the user as actor. A home address is a durable, correctable fact linked to a place. It needs no task or reminder. |
| What does Smriti remember about itself? | Keep a limited history of its actions, linked to the relevant memory. Use it to explain reminders and avoid duplicates. Apply deletion rules to this history too. |

## Speaking without names

A person may recognize a face or remember a job while struggling to retrieve a name. Accept “उसको”, “उन्हें”, “वो”, “ये” and “वहाँ” in Hindi or transliterated speech. Use the current exchange, recent topics, roles and places to find candidates. When several fit, ask one short question using a distinction the person might recognize.

> **User** — वो कल आएँगे।
> **Smriti** — पंखे वाले या गेट वाले?
> **User** — गेट वाले।
> **Smriti** — ठीक है, गेट वाले कल आएँगे।

If neither fits, ask “उनसे किस काम की बात हुई थी?” If the user cannot say, preserve the unresolved observation under the retention policy. Leave existing commitments unchanged. Never insist on a name.

For “वहाँ जाना है”, a place question such as “क्लिनिक या शादी वाले हॉल में?” is useful only when both places are grounded in context. With no candidates, ask “कहाँ जाना है?” Allow “अभी याद नहीं” and end the clarification without guessing.

## One job, several days

> **User** — गेट की वेल्डिंग के लिए दो हज़ार रुपये एडवांस दिए हैं।
> **Smriti** — इसमें क्या-क्या काम तय हुआ था?
> **User** — शुक्रवार को कब्ज़ा बदलेंगे और शनिवार को कुंडी लगाएँगे।

Here is a proposed representation. The advance covers the job. No evidence establishes the total price or the amount allocated to either item.

~~~mermaid
graph TD
    M[Gate repair memory] --> J[One repair commitment]
    M --> P[Advance of ₹2000]
    P -->|applies to| J
    J --> A[Replace hinge on Friday]
    J --> B[Fit latch on Saturday]
    A -->|schedule revised| R[New date if confirmed]
    J -->|supported by| O[Voice note and clarification]
~~~

- If the scope is already clear, skip the extra question. A simple job can stay a single task. If scope is unknown, record that gap and allow the user to move on.
- On Friday ask “क्या गेट का कब्ज़ा बदल गया?” A yes completes only that item. On Saturday ask about the latch. A worker's arrival alone closes neither item.
- If the latch moves to Monday, revise its schedule under the same job. Keep the hinge complete. Stop obsolete prompts.
- If all agreed items are complete, close the work. Keep payment status independent. “काम हो गया, पैसे देने बाकी हैं” leaves an obligation for the user. An advance alone establishes neither full payment nor a remaining balance.

## What the assistant can honestly report

Proposed history for one reminder, with times shown only for illustration.

| Time | Evidence | Safe interpretation |
|---|---|---|
| 09:00 | Scheduler requested a notification | Attempted |
| 09:01 | Device reported a vibration request | Device received the request. Whether the user felt it is unknown. |
| 09:05 | User said “बाद में याद दिलाना” | Acknowledged and deferred. Work remains open. |

If the platform only records an attempt, say “मैंने नौ बजे सूचना भेजने की कोशिश की थी।” Keep requested, delivered, acknowledged and completed distinct. Store only the operational detail needed for recall and troubleshooting. Expire associated logs and avoid retaining deleted content in notification text.

## Scenario backlog

The first workflows are the repair, invitation, temporary errand and unknown outcome in the [demo plan](product.md). The following cases test the generality of the graph without expanding the initial release.

| Spoken example | Expected behavior |
|---|---|
| मेरा घर कहाँ है? | Use a confirmed home address if available. Never infer home from a frequent visit. |
| शायद चाबी गाड़ी में रखी थी। | Preserve uncertainty. A later confirmed location changes the answer to “last recorded location”. |
| मैंने बेटे को बिल भरने को कहा है। | Track a request. Acceptance and payment remain unknown. |
| मुझे रोज़ थोड़ा पढ़ना है। | Capture a personal goal. Ask about reminder timing only if needed. |
| हर महीने पाँच तारीख को किराया देना है। | Completing one occurrence leaves the recurring plan active. |
| पिताजी को बिना चीनी की चाय पसंद है। | Attribute the preference to the father. |
| मोहन जी मेरी बेटी के ससुर हैं। | Preserve the relationship through the daughter. |
| डॉक्टर आज क्लिनिक में नहीं बैठेंगे। | Limit the negative claim to today. |
| अगर बारिश नहीं हुई तो कल बाज़ार जाएँगे। | Keep the condition attached to the plan. |
| रमेश और सुरेश को पाँच-पाँच सौ दिए। | Record two recipients and two amounts. Do not assume loans. |
| शादी में पूरे परिवार को बुलाया है। | Recall who was invited. Sharing with anyone else requires consent. |

## Next experiment

Start with paired text examples that differ by one fact, such as “आए थे” versus “काम कर दिया” or “पैसे दिए” versus “पैसे देने हैं”. Check the extracted evidence, proposed graph change and whether a clarification is necessary. Include an unresolved pronoun case where the correct output changes no existing record. Review suggested vocabulary additions using synthetic examples before speech testing.

## 28 December · What should the LLM return?

Use [schema-guided extraction](extraction.md) from the first experiment. Return both evidence-backed interpretations and proposed operations in a single response. The memory manager retrieves context, checks proposals and owns any writes. No separate model is required for the manager. Compare the same utterance under different contexts to measure reference resolution and appropriate clarification. Skip the unguided run.

## 28 December · Clarification can wait

A person may recognize an earlier statement when it is replayed much later. Preserve the original evidence, timestamp and unresolved reference under a retention policy, even when conversational focus expires. Offer clarification without forcing a reply. A later question can retrieve the quote with a warning about uncertainty. Link only after clarification against current candidates. A report of someone returning money cannot establish that the user made an outgoing payment. See the [Phase 2 experiment](../experiments/README.md).

## 28 December · Generalize the extraction experiment

Replace the domain-specific V1 categories with independent semantic fields. Use one scenario description and a field glossary for all inputs. Leave predicates and roles open for the model to infer. Keep evaluation examples, prompt tuning and graph vocabulary approval separate. See [V2 extraction](extraction.md).

## 28 December · Hindi first, with clarification when useful

The long-term goal is companionship throughout a person's life. Smriti can speak only from recorded evidence, and a long relationship still permits selective forgetting.

V2 passed 11 of 23 strict checks. Candidate retrieval and recall were conflated, and optional details often appeared as unresolved issues. [V3](extraction.md) separates interpretation from identity, clarification and memory operations. Keep Hindi as the initial evaluation language. Explore embedding-based concept suggestions and use descriptive choices for people with the same name. Ask only when the answer matters, including close to a task date.

## 28 December · Restore context when asking later

At delivery, remind the person when they spoke and what they said, include directly linked details still available, and restate the verified activity date and time if known. Only then ask one short question. The time chosen to ask does not establish the time of the activity. Recheck pending status and expiry before speaking. Never rely on the person remembering the original conversation. Use a private interaction for the full recap.

The first live V3 sample passed four structural checks. Manual review found an incorrect kinship role (“पिता का पिता” for “ससुर”) and misleading nearest concepts. Similarity alone cannot authorize graph changes. Review argument direction and evaluate phrase-level context and abstention before trusting a match.

## Fixed ontology and first persistent graph

Embedding similarity should reduce the number of representations of the same meaning. Freeze the six retrieval concepts. Never create a label from an unmatched phrase. Preserve the source statement even when the classifier abstains. Keep the original predicate as evidence of interpretation, separate from the retrieval label.

Use SQLite for the first local graph to keep the prototype runnable without a database service. This is a storage choice for the experiment. Reconsider it if graph traversal or synchronization requires more.
