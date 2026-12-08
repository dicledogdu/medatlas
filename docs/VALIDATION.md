# Validation plan

MedAtlas is evaluated as a literature discovery and preliminary review assistant.
Software correctness, retrieval relevance and scientific source support are
separate questions. None of the measures below establishes clinical validity.

## 1. Software and corpus checks

Run the Python/JavaScript suites, dependency resolution checks and live local
API/browser checks. Verify record counts, stable identifiers, index/corpus
compatibility, source totals, year totals and error handling. Record software
versions and corpus fingerprints. Preserve the old environment/index before
upgrades. Report code coverage with test files excluded.

## 2. Retrieval pilot

The fixed set in `evaluation/questions.json` contains 20 English queries and
five paired Turkish queries. The broad domains and relevance criteria are
written in the specification. This is a development set, not a representative,
random or independently held-out benchmark.

For each query, retrieve five semantic results and five TF-IDF cosine results.
Use the same translated English query for both methods in Turkish cases.
Deduplicate and shuffle the candidate union for blinded review. Preserve the
full ranked lists locally and do not show method/rank to human reviewers.

Grades: 2 = directly addresses the condition/population and method/outcome;
1 = useful background or only part of the question; 0 = irrelevant. Reviewers
may abstain when the excerpt is insufficient. Unknown labels are not zeroes.

Report strict direct precision@5, partial-or-direct@5 and reciprocal rank.
Compare methods only on questions with complete labels for both. Report the
number of complete/total queries alongside every aggregate. Do not report
recall without an appropriate relevance denominator or claim clinical accuracy.

Local Qwen screening is a provisional debugging aid. Valid JSON and a verified
quote do not prove correct relevance grading. A model used in the application
is not an independent evaluator. Keep these results separate from expert labels.

## 3. Independent relevance review

Recruit two reviewers familiar with the literature domain. Record pseudonymous
reviewer codes and relevant expertise, not personal or patient information.
Have them label the blinded candidates independently. Preserve disagreements,
report overlap/agreement and adjudicate without seeing method names. Do not
substitute agent/model labels for completed human review.

Select a separate held-out question set before tuning retrieval. If ranking or
prompts are changed using this pilot, label the result development performance,
not an independent generalization result.

## 4. Report source support

Preselect cases in `evaluation/report_cases.json`. Generate reports from three
retrieved sources. Audit the first three factual assertions in each report,
excluding headings, recommendations and generic limitations. For each assertion
record its cited source IDs, the relevant excerpt and one of: supported,
partially supported, unsupported, or not verifiable from the supplied excerpt.

A citation-ID pass only means the cited source was retrieved. Source entailment
must be assessed separately. Assistant/model screening is preliminary. Have an
independent domain reviewer verify claims before publishing groundedness scores.
Do not infer full-text support from an abstract when the necessary information
is absent. Do not present sampled-claim results as an audit of every assertion.

## 5. Actual usability sessions

Use `evaluation/USABILITY.md`. At least three real participants should attempt
the same tasks without coaching. Report task success, observed completion time,
critical failures and comments; preserve incomplete sessions. Do not invent
participants or turn scripted agent/browser checks into user-study results.

## Release interpretation

A transparent research-prototype release can describe measured software behavior
and clearly labelled pilot findings. Scientific validation and clinical fitness
must not be claimed without independent evidence. Keep outstanding gates visible
in `docs/RELEASE_CHECKLIST.md`.
