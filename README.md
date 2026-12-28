# Smriti · स्मृति

**स्मृति — आपका याद रखने वाला साथी।**

Smriti aims to be a lifelong Hindi-first voice companion for older adults who have difficulty remembering everyday conversations and commitments, including people experiencing memory changes after a stroke. Its goal is to support independence. It provides no diagnosis or treatment.

**Project status — design stage, 26 December 2026.** This repository documents the proposed experience and engineering decisions for the [Sarvam Year-End Hackathon](https://www.sarvam.ai/year-end-hackathon). Hindi extraction and local graph storage are experimental. The complete companion is still in design.

## Why Smriti?

A person may forget a conversation before they can summarize it, or forget to check a reminder list. Smriti should accept an intentional voice note or an existing, consented call recording, notice unfinished business, and ask about it at a useful time.

## A day with Smriti

All examples are fictional.

> **User** — मैंने शर्मा जी को पंखा ठीक करने के लिए 500 रुपये दिए हैं। उन्होंने कहा है कि वह शुक्रवार को आएंगे।

Smriti records the reported payment and keeps the repair open. Later, the user asks a question.

> **User** — मैंने शर्मा जी को कितने पैसे दिए थे?
> **Smriti** — आपकी रिकॉर्डिंग के अनुसार, आपने शर्मा जी को 500 रुपये दिए थे।

On Friday, a notification invites the user to check in.

> **Smriti** — क्या शर्मा जी आज पंखा ठीक करने आए थे?
> **User** — नहीं, उन्होंने कहा है कि कल आएंगे।

Smriti moves the follow-up to Saturday. A visit alone would still leave the repair unconfirmed. Once the user confirms the repair, reminders stop. Temporary details can expire under the user's retention preferences.

## Design notes

- [Phase 2 experiments](experiments/README.md) test schema-guided extraction and deferred clarification.

- [Memory schema V0.1](docs/schema.md) defines graph constraints and walks through a fictional multi-day job.

- [Discussion and decisions](docs/decisions.md) records how the design evolved and the scenarios we plan to test.

- [Product and demo plan](docs/product.md) covers the intended users, interaction, scope, schedule and evaluation.
- [Memory and architecture](docs/memory.md) traces an evolving loan, explains how forgetting works, and records unresolved engineering decisions.

## Public repository boundaries

Use fictional examples and synthetic recordings for development and demos. Keep credentials, personal recordings, transcripts, local databases, exports and sensitive logs outside this repository. Review staged files before publishing. Consent to record a conversation does not imply consent to publish it.
