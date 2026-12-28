# Phase 2 · Schema-guided extraction

Run from the project root using the existing Sarvam SDK environment (sarvamai 0.1.52 and Pydantic 2). The offline suite uses synthetic objects and temporary SQLite storage. It requires no API key.

```sh
.venv/bin/python -m unittest discover -s experiments -v
```

For one live call with two plausible loans, run the first command. The second runs all nine synthetic cases including that one. Each case requests one completion with retries disabled. Credentials come from SARVAM_API_KEY or the local .env file.

```sh
.venv/bin/python experiments/extract.py ambiguous
.venv/bin/python experiments/extract.py all
```

The runner sends a Pydantic-generated schema in the prompt, requests JSON, then validates locally. It reports model output, latency, available usage and mismatches. The cases cover missing, ambiguous and focused context, later recall, negation, Hinglish, correction, a visit and two tasks. Scores check expected actions and selected fields. Human review is still needed for semantic support and the wording of clarifications.

## Deferred recall

The [contract](../docs/extraction.md) is narrowed to two proposed actions for this experiment. A missing target with a repayment report can be saved separately as pending evidence. The recall case supplies a synthetic candidate, not a complete retrieval system.

> **User** — क्या मैंने पैसे दिए थे?
> **Smriti** — आपने कहा था, “उसने बाकी पैसे भी लौटा दिए।” मुझे नहीं पता कि किसने पैसे लौटाए। इससे यह पता नहीं चलता कि आपने भुगतान किया था। अगर याद हो तो बताइए, किसने पैसे लौटाए?

The offline prototype tests reopening the store, quoting the note, unique exact-name clarification, expiry on lookup and deletion. Clarification links evidence only. It never changes balances. The caller supplies expiry as Unix seconds. The experiment uses fictional notes only. It has no background purge, encryption, production graph integration or automatic writes from live predictions.
