# Phase 2 · General extraction V2

Every call uses the same description of Smriti and field definitions generated from [the schema](extract.py). The only case data sent are the current utterance and context. [Synthetic fixtures](cases.py) hold expectations separately. No graph changes are executed.

From the project root with the existing Sarvam SDK and Pydantic 2 environment, run the offline tests.

```sh
.venv/bin/python -m unittest discover -s experiments -v
```

For live evaluation choose one command. The sample runs four calls covering an uncertain location, a family relationship, an ambiguous destination and two related tasks. The full run includes the sample and uses 23 calls. A case name runs just that case.

```sh
.venv/bin/python experiments/extract.py sample
.venv/bin/python experiments/extract.py all
.venv/bin/python experiments/extract.py family
```

The runner reads SARVAM_API_KEY from the environment or local .env. It prints synthetic outputs including malformed replies, field errors, latency and available usage. Keep real recordings and personal information out of the fixtures.

A pass means selected expectations and structural checks passed. Review free-form predicates, roles, direction, clarification quality and missing facts manually. Dates and quantities remain source text for downstream interpretation. V1's nine-case score and V2's broader checks measure different things.

The SQLite prototype in pending.py stores unresolved evidence for later recall and supports exact-label clarification, expiry on lookup and deletion. Its tests use temporary storage. Live predictions do not populate it.
