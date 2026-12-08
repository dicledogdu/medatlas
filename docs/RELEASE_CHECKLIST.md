# Pre-publication checklist

This record documents release preparation. The owner approved MIT licensing,
accepted the residual historical contact visibility and authorized public sharing
as an experimental local research prototype.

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
- GitHub CI checks each `main` update on Python 3.11–3.13.
  The [latest Actions result](https://github.com/dicledogdu/medatlas/actions/workflows/tests.yml)
  is the verification record for the published commit, rather than a stale checkbox.

## Owner decisions and evidence gates

- [x] Owner selected MIT; LICENSE added. Third-party data/model rights remain separate.
- [x] Owner authorized cleanup; reachable branch history was rewritten after
      a verified local backup. Personal contact removed from reachable objects.
- [x] GitHub may retain old SHA-addressed commits. The owner accepted residual
      email visibility; complete service-side erasure is not claimed. The support
      request remained a draft and was not sent.
- [x] Rechecked upstream/advisory scanner findings and supported embedded-Chroma
      configuration; four unique unresolved advisories remain documented in
      SECURITY.md. No Chroma HTTP service or model-selection API is exposed.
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
