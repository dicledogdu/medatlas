# Retrieval and source-support pilot

The fixed query file contains 20 English research queries plus five paired Turkish
queries. Criteria are explicit; this is a development pilot, not a clinical gold
standard. The semantic retriever is compared to a 30,000-feature word/bigram
TF-IDF cosine baseline built from the same corpus titles and abstracts.

```bash
python -m evaluation.run_pilot --judge
python -m evaluation.run_pilot --judge --resume
```

The local application and corpus must already be running/installed. English
retrieval does not use Ollama; Turkish queries use the application's local
translation. Provisional screening requires the configured local Ollama model.

Outputs in `evaluation/runs/pilot-1/` are deliberately ignored by Git:

- `retrieval.json`: rankings, original and translated queries, abstracts,
  corpus fingerprint, timings and the TF-IDF build time.
- `blind_review.json`: shuffled candidates without method/rank.
- `machine_judgments.json`: provisional local-model grades and quote checks.
- `summary.json`: completeness, paired metrics and explicit limitations.

Do not compare method means based on different subsets. The primary paired
comparison uses only queries complete for both methods. Quote-matching is an
integrity check, not proof of clinical relevance. General-model screening can
be biased or wrong and is not independent validation.

Human grades should be collected independently using the blind review kit.
Record uncertain/missing judgments as unknown, never as a successful match.
A single pilot should not be used both to tune a retriever and to claim held-out
performance. See `docs/VALIDATION.md` and `USABILITY.md` for the remaining steps.
