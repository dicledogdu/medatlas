# Pre-publication assessment — 8 December 2026

## Interface and documentation

English is the default for fresh browser profiles, API requests and reports.
Existing explicit language preferences are respected; optional Turkish remains.
The README is English. Article content remains in the original language.
This assessment records the baseline taken while the repository was private.
The owner later approved public sharing under the name `dicledogdu/medatlas`;
see the release checklist for the accepted scope and limitations.

## Software verification

- 64 Python tests and 5 JavaScript tests passed; targeted fatal-error lint passed.
- Sampled line coverage: 62.9%. This is not exhaustive path coverage.
- Updated installed environment passes `pip check`.
- Actual 50,482-record corpus: English/Turkish retrieval, reports, themes,
  timeline, source totals, unavailable IDs and responsive health endpoint passed.
- Local report examples took 21.12 seconds in English and 28.11 seconds in Turkish;
  these are individual observations, not a controlled latency benchmark.
- Browser verified English selection persists across reload, dark mode works,
  English statistics render and no console errors were captured in this check.
- A separate environment and copied index were tested before adopting upgrades;
  original environment and index backups remain local outside the repository.
- Embeddings sampled on 50 texts had minimum cosine 0.99999988 against the old
  environment. Apple GPU sample also passed. All 25 original translated pilot
  queries retained the same top-five order after adoption; this excludes translation variability.
- CI configuration updated; appropriate CPU wheels checked for Python 3.11–3.13.
  Remote CI has not run on these unpushed changes.

## Retrieval pilot

25 fixed development questions (20 English, five Turkish pairs) were run against
semantic retrieval and a TF-IDF baseline on the same corpus. The shuffled union
contains 224 question/candidate pairs. A local Qwen model screened relevance;
this is the same model family used by the app and is not independent validation.
Only 11/25 questions had complete quote-verified labels for both methods.
On that incomplete, selected subset, provisional direct precision@5 was 0.4182
for semantic retrieval and 0.3273 for TF-IDF. These values cannot establish that
one method is better: labels are not expert-validated, missingness is selective,
and the questions are neither random nor held out. No recall estimate is available.
No successful human review or user study is claimed. Use the blinded review kit
and the documented protocol with actual reviewers/participants.

## Source-support pilot

Five preselected reports were generated with three retrieved abstracts each.
A preliminary AI-assistant comparison of the first three factual assertions per
report found 11 supported and four partially supported assertions (15 total).
This is not a population accuracy estimate or domain-expert review. Later
unscored passages contained unsupported generalizations, including conclusions
about absent evidence from truncated abstracts and a staff-training omission.
The prompt was strengthened to preserve populations/designs/outcomes, cite factual
sentences and avoid absence claims from excerpts. Subsequent bilingual integration
passed, but that does not prove the prompt eliminates these content errors.
Citation ID validation rejects absent/out-of-range identities; it cannot verify
whether sources entail a scientific claim. See `MedAtlas-source-review.json`.

## Security and publication decisions

The full installed-environment audit now has five advisory entries in one package,
representing four unique Chroma advisories (one duplicate scanner entry), with no
scanner-provided fix versions. The supported application uses embedded Chroma,
fixed trusted model configuration and loopback binding; no Chroma HTTP tenant or
collection-management service is exposed. Endpoint absence is regression-tested.
This is a documented reachability assessment, not an upstream fix or certification.
See SECURITY.md and the linked advisories before changing deployment scope.

The best-effort source/history credential-pattern scan found no matching secrets.
One historical contact fingerprint needs owner review; no history was rewritten.
Raw abstracts, indexes, weights, evaluation excerpts and .env remain ignored.
The owner selected MIT and LICENSE has been added.
Independent relevance/source review and actual usability sessions remain outstanding.
The source repository has not been made public, and these results do not justify
claims of clinical validity, exhaustive coverage or validated research gaps.

## Bundled starter follow-up

The repository now includes a separate 2,000-record CC BY-labelled Europe PMC
starter with portable vectors and ten themes (about 4.8 MB). The private 50,482
record corpus is still excluded. A clean source copy with no data, index or model
cache installed the packet in 4.0 seconds and completed English retrieval after
downloading MiniLM; attribution metadata was present and repeat setup preserved
the installation. This used the existing Python environment on macOS, not a newly
provisioned Windows/Linux machine. Seventy Python and five JavaScript tests pass,
including checksum/rights/vector rejection and existing-corpus preservation.
See data/README.md for source, per-record attribution and license limitations.

## Private release follow-up

MIT was explicitly selected by the owner. A verified full local Git bundle was
created before authorizing/replaying history cleanup. All reachable Git blobs and
commit metadata were checked for the removed contact; the current pattern scan
has no historical contact fingerprints. GitHub still resolves an old SHA, so
complete service-side erasure has not been claimed. The owner subsequently
accepted residual contact visibility and approved public sharing. A support-request draft was prepared for the owner, not submitted.
GitHub Support determines eligibility for retained-object removal. Old clones
should not push the prior history back into the cleaned repository.

The updated full environment audit still reports five entries representing four
unique Chroma advisories, without scanner-provided fixed versions. Embedded-only
reachability and fixed/pinned model configuration remain the supported scope;
these findings were assessed, not patched upstream.
