# Product and demo plan

[Smriti](../README.md) · Design discussion · 26 December 2026

## Agreed direction

The primary user is an older Hindi speaker who can manage everyday activities but may forget recent conversations or intended actions. The design must work even when the user cannot recall what to ask about. Asking for a summary after each call would miss precisely those conversations.

Prioritize Hindi, English and mixed Hindi-English speech. Start with a mobile-friendly web interface and test actual notification delivery early. Support intentional voice notes and imports of existing call recordings with informed consent. Manual import still requires someone to remember to initiate it. This remains a limitation.

Everyday interactions should work entirely by voice after activation, including clarification, corrections and forgetting. Screen controls are optional aids. See the [spoken examples](decisions.md#speaking-without-names).

## Proposed interaction

Use one large microphone button for saving, asking, correcting and closing tasks. Give distinct feedback when recording starts and when saving succeeds. Show readable Hindi text alongside spoken responses, with a replay control and a visible stop button. Keep recording upload separate from the everyday voice flow.

| What the person says | What Smriti should do |
|---|---|
| आज मुझे क्या करना है? | Read a short list of open items due today. |
| मैंने पाँच सौ नहीं, पंद्रह सौ दिए थे। | Correct the matching payment. Ask which payment if several fit. |
| मुझे याद नहीं आ रहा है। | During an active session, offer a short prompt about recent or pending items. |
| कल याद दिलाना। | Reschedule the current reminder. Clarify if no item is in focus. |
| हो गया। | Close the item in focus and stop its reminders. |
| इसे भूल जाओ। | Identify what would be deleted and resolve ambiguity before deleting. |
| इसे हमेशा याद रखना। | Exempt the selected item from automatic expiry until the user changes that choice. |

A notification should invite interaction without broadcasting personal details on a locked phone. Offer spoken context after the user opens it. A missed notification leaves the outcome unknown. Avoid repeated prompts without a user-controlled limit.

## Demo scenarios and acceptance criteria

1. **Repair and follow-up.** Use the [fan repair example](../README.md). Retrieve ₹500 with evidence, deliver a notification, reschedule the same commitment, then confirm completion. Check that no stale reminder fires.
2. **A family invitation.** Import a synthetic two-speaker recording containing “अगले रविवार को मेरी बेटी की शादी है। शाम सात बजे पूरे परिवार के साथ आना।” Identify the invitation, intended attendees and time. Confirm the calendar date if ambiguous. Answer a venue question honestly if no venue was given. Let the user repeat the details to family. Do not contact anyone automatically.
3. **A short-lived errand.** Save “आज दूध ले आना।” Confirm completion, demonstrate expiry using a controlled demo clock, then verify that recall and search no longer return the errand. An unrelated open obligation must survive.
4. **An unknown outcome.** Ask whether a loan was repaid when the only evidence is a promise. Explain what was promised and that repayment is unconfirmed. See the [loan timeline](memory.md#an-evolving-loan).

## Scope and sequence

The proposed minimum is a complete capture, recall, notification, update and forgetting cycle. If time gets tight, simplify the interface and limit call imports to short recordings. Preserve evidence checks and test at least one actual phone notification.

| Date in 2026 | Proposed milestone |
|---|---|
| Dec 26 | Agree on graph semantics, prepare synthetic examples, test API access and phone notification feasibility. |
| Dec 27 | Connect transcription, extraction, persistence and evidence-based recall. |
| Dec 28 | Add spoken interaction, follow-ups, completion, rescheduling and expiry. |
| Dec 29 | Test Hindi and Hinglish scenarios, review privacy, record a demo and prepare submission. |
| Dec 30 | Keep a buffer for fixes and submit before the organizer's cutoff. |

The [event listing](https://luma.com/b6qvpfh5) gives December 30 as the submission date. Verify the exact cutoff before relying on that day. Open Initiative is the proposed track. The [organizer](https://www.sarvam.ai/year-end-hackathon) encourages public repositories, daily commits and progress updates.

Stretch goals include a daily briefing, partial repayment calculations, person history and prompts for missing details. Defer automatic call capture, general speaker identification, passive listening, family access and hardware.

## Limits and future directions

- **Medication.** A scheduled dose, a delivered reminder and a reported dose are distinct observations. Someone may take medicine and forget to log it. Exclude medication adherence from the MVP. Never infer ingestion from silence or suggest repeating an uncertain dose.
- **Recall cues.** Explore local recognition of “मुझे याद नहीं आ रहा है” or “याद रखो” followed by gentle vibration. Wait for intentional activation. Test false triggers and battery use before considering passive mode.
- **Wearable.** A pendant, clip or wristband could provide a large button, microphone, speaker, vibration and Bluetooth connectivity to the phone.
- **Family support.** Explore revocable, item-specific permission for a trusted person to contribute or receive information.

## Evaluation and budget

Start with the four scenarios above. Expand toward 30–50 synthetic cases covering Hindi, English, Hinglish, negation, ambiguous dates, multiple speakers, corrections and missing evidence. Track amount and payment direction, speaker and task ownership, date accuracy, evidence support, correct abstentions, duplicate reminders, deletion failures, latency and credits per interaction. Treat invented payments or false completion claims as release blockers. The first local chat call succeeded. Workflow metrics remain unmeasured.

The initial budget is 100 Sarvam credits. A provisional split reserves 15 for transcription, 25 for extraction and recall, 10 for speech synthesis, 20 for integration tests, 20 for the demo and 10 for contingency. Check actual account pricing before estimating capacity. Reuse synthetic fixtures for repeatable tests.
