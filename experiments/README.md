# Phase 2 · Hindi extraction V3

Use Python 3.12 with the existing Sarvam SDK environment, Pydantic 2 and httpx. From the project root, run offline tests and a synthetic deferred clarification walkthrough.

```sh
.venv/bin/python -m unittest discover -s experiments -v
.venv/bin/python experiments/review.py
```

For a live trial run one of these commands. A single case uses one chat request, sample uses four and all uses twenty. The optional embeddings flag adds one batch if there are grounded predicates.

```sh
.venv/bin/python experiments/extract.py family
.venv/bin/python experiments/extract.py sample --embeddings
.venv/bin/python experiments/extract.py all
```

The [Hindi cases](hindi.py) supply only the utterance to the model. The [extractor](extract.py) validates local mention links and source spans. Review the printed output, including roles, relationship direction, conditions and omissions. A structural pass alone cannot establish semantic accuracy. Use synthetic inputs only.

The [review helpers](memory.py) can compare known names and context, prioritize a question or group evidence under a fixed vocabulary. The [offline example](review.py) uses a hand-authored extraction and a supplied appointment time. It runs the clarification steps separately from live extraction. No production graph writes, scheduled notifications or spoken playback are implemented.

## Local graph and fixed vocabulary

Use embeddings to consolidate wording under the six existing labels. No new concept is created. The optional embedding request now sends complete synthetic evidence spans and the Hindi reference expressions. A single batch can check two paraphrase pairs and two out-of-scope statements without running chat extraction.

```sh
.venv/bin/python experiments/group.py
```

To save a fresh synthetic sample locally and review it, use the commands below. The first command makes four chat requests and one optional embedding batch. Omit --embeddings to store evidence without labels. The remaining commands are offline.

```sh
.venv/bin/python experiments/extract.py sample --embeddings --store smriti.sqlite
.venv/bin/python experiments/graph.py smriti.sqlite --text मोहन
.venv/bin/python experiments/graph.py smriti.sqlite --concept located_at
```

Storage is opt-in. Each run appends new observations, including structurally grounded claims that fail semantic checks. These are experimental records. Review them before using any answer. The local database is unencrypted. Use synthetic examples only.

The SQLite graph links memories to observations, claims and their local mentions. A caller can append observations to a known memory ID. Mentions with matching text are not automatically merged. Recall returns the evidence, modality and polarity. Graph.forget removes a whole topic and its dependents. Exercise persistence and deletion with the offline tests. Selective redaction within shared audio, deduplication across repeated imports and production reminders remain open.

## Historical V2

Every call uses the same description of Smriti and field definitions generated from [the V2 schema](extract_v2.py). The only case data sent are the current utterance and context. [Synthetic fixtures](cases.py) hold expectations separately. No graph changes are executed.

From the project root with the existing Sarvam SDK and Pydantic 2 environment, run the offline tests.

```sh
.venv/bin/python -m unittest discover -s experiments -v
```

For live evaluation choose one command. The sample runs four calls covering an uncertain location, a family relationship, an ambiguous destination and two related tasks. The full run includes the sample and uses 23 calls. A case name runs just that case.

```sh
.venv/bin/python experiments/extract_v2.py sample
.venv/bin/python experiments/extract_v2.py all
.venv/bin/python experiments/extract_v2.py family
```

The runner reads SARVAM_API_KEY from the environment or local .env. It prints synthetic outputs including malformed replies, field errors, latency and available usage. Keep real recordings and personal information out of the fixtures.

A pass means selected expectations and structural checks passed. Review free-form predicates, roles, direction, clarification quality and missing facts manually. Dates and quantities remain source text for downstream interpretation. V1's nine-case score and V2's broader checks measure different things.

The SQLite prototype in pending.py stores unresolved evidence for later recall and supports exact-label clarification, expiry on lookup and deletion. Its tests use temporary storage. Live predictions do not populate it.

### Context at clarification time

In the V3 review demo, the calendar time is a synthetic input. The helper reads still-pending evidence by ID at delivery, includes explicitly linked pending excerpts and ends with one question. The demo supplies the alternatives. It has no calendar integration or automatic selection of related records.
