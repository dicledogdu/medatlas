# Pre-publication checklist

This is a reviewable release preparation record, not authorization to publish.
The repository remains private until its owner resolves the outstanding decisions.

## Engineering gates

- [x] English-first interface and English README; optional Turkish mode retained.
- [x] Fixed pilot questions and explicit relevance criteria prepared.
- [x] Semantic retrieval and lexical baseline runner prepared.
- [x] Blinded review data and actual-user session protocol prepared.
- [x] Citation identity validation distinguishes IDs from scientific entailment.
- [x] Private development data/model/evaluation excerpts excluded from Git; attributed OA starter is a documented exception.
- [x] New dependencies tested in a separate environment with an index copy.
- [x] Embedding numerical compatibility sampled before any index upgrade.
- [x] Final adopted environment, full regression suite and live checks recorded.
- [ ] Remote CI checked on the exact private release commit.

## Owner decisions and evidence gates

- [x] Owner selected MIT; LICENSE added. Third-party data/model rights remain separate.
- [ ] Review contact information present in earlier Git history. The current
      source uses environment configuration; past blobs may still expose contact
      details when the repository becomes public. No history was rewritten.
- [ ] Review the explicit embedded-Chroma security assessment and recheck upstream
      advisories. Do not describe unresolved scanner findings as patched.
- [ ] Have independent domain reviewers grade the blinded retrieval candidates.
- [ ] Have a domain reviewer assess sampled report claims against their sources.
- [ ] Run and record at least three real usability sessions.

## Claims allowed before expert review

Describe software behavior, corpus counts, documented test results and clearly
labelled development-pilot observations. Do not claim validated medical accuracy,
validated search precision/recall, exhaustive literature coverage, established
research gaps, or a completed user study based on model/agent/browser checks.

The private corpus and model weights are excluded. The attributed OA starter is
an intentional data exception. MIT does not relicense third-party materials.
