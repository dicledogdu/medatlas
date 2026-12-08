# MedAtlas

**A local research assistant for exploring health literature.**

MedAtlas collects article metadata and abstracts, retrieves related studies,
and generates source-linked research summaries with a local Ollama model.
Developed within TÜBİTAK 2209-A. Repository: `dicledogdu/tubitak`.

**Status:** research prototype undergoing pre-publication assessment.
English is the default interface and report language; Turkish remains available.
Paper titles and abstracts stay in their original language.

## What it does

- Collects PubMed records through Europe PMC, arXiv preprints and Crossref metadata.
- Merges duplicate identifiers/titles and saves pagination checkpoints in SQLite.
- Searches a persistent ChromaDB index using 384-dimensional MiniLM embeddings.
- Translates Turkish queries locally when Turkish mode is selected.
- Generates English or Turkish RAG summaries with numbered retrieved sources.
- Displays TF-IDF/MiniBatchKMeans themes, publication years and source counts.
- Supports light/dark mode, keyboard navigation and saved browser preferences.

The local snapshot collected on **8 December 2026** contains **50,482**
abstract-bearing records and **15** computed themes. Primary sources:
49,396 PubMed, 600 arXiv and 486 Crossref records. Merged source matches are
preserved separately. These files and downloaded models are **not** in Git.

## Requirements

- Python 3.11–3.13. Local checks were performed on macOS / Python 3.11.
- A modern browser.
- Ollama and a local model for report generation and Turkish query translation.
- Disk space for Python packages, the embedding model and the local corpus/index.

English retrieval, collection and theme computation do not require Ollama.
This application is designed for local use, not an exposed multi-user service.

## Install

```bash
git clone https://github.com/dicledogdu/tubitak.git
cd tubitak
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows, activate `.venv\Scripts\Activate.ps1` and copy `.env.example`
to `.env`. Do not commit `.env`.

### Configure Ollama

The default model is `qwen3:4b-instruct`. Change it in `.env` if needed:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b-instruct
OLLAMA_TIMEOUT=180
```

```bash
ollama pull qwen3:4b-instruct
ollama serve
```

If the Ollama desktop service is already running, do not start a second server.
MedAtlas checks the actual service and selected model through `/api/llm/status`.
Use **Refresh status** after starting Ollama or installing a model.
No paid remote LLM provider is used by default.

## Run with the included starter

```bash
python veri_toplama/main.py
```

The repository download includes a **2,000-article open-access starter** (about
4.8 MB) with portable precomputed search vectors and ten themes. On first startup,
MedAtlas verifies SHA-256 hashes and installs it into an empty local database.
There is no need to collect or embed these articles again. Attribution and license
links are retained. See [the starter data notice](data/README.md).

The separate **50,482-record development corpus is not redistributed**: its
abstracts do not all have verified redistribution rights. The ready starter is a
smaller convenience sample; the application displays the count actually installed.
Existing corpus/index/theme files are preserved. Start only one instance during
initial setup. A damaged packet stops startup with a verification error; restore
the packet from a trusted checkout. `MEDATLAS_AUTO_SETUP=0` starts empty instead.
Custom `CHROMADB_PATH` installations are not automatically populated.

MiniLM model weights download from Hugging Face on the first search; this requires
Internet access once. Ollama and its selected model are still installed separately
for reports and Turkish query translation. English search does not need Ollama.

## Collect or extend your own corpus

To collect a larger personal corpus rather than use only the starter:

```bash
python veri_toplama/collect.py --target 50000 --start-year 2015
python veri_toplama/index_corpus.py --device cpu
python veri_toplama/main.py
```

Apple Silicon indexing can use `--device mps --batch-size 128`. The first
indexing run downloads MiniLM into `veri_toplama/model_cache/`.
Stop the web server during indexing and restart it after theme generation.
Set `MEDATLAS_AUTO_SETUP=0` if you intentionally want an empty installation.

- Application: <http://localhost:8000>
- API documentation: <http://localhost:8000/docs>
- Ollama status: <http://localhost:8000/api/llm/status>

The server binds to `127.0.0.1`. Browser origins are restricted to the local
application. MedAtlas does not run the Chroma HTTP server.

### Resume or extend collection

The same command resumes from saved pages. Increase `--target` to extend the
corpus. Use `--sources pubmed`, `--sources arxiv` or `--sources crossref` to
select a source; `--sources pubmed --topup-only` fills the target with a general
PubMed query. `--export-only` exports the existing SQLite corpus to CSV.

Updates use stable paper IDs and content hashes. Indexing skips unchanged
records and removes obsolete entries managed by this pipeline. Back up the
corpus and index before changing database or embedding dependencies.
Changing embedding models requires a compatible, separately rebuilt index.

## How to interpret the output

The application is a **literature discovery and preliminary review assistant**.

- Similarity scores describe embedding similarity, not clinical confidence.
- Reports review only the retrieved papers, not the entire database.
- Citation identity checks can reject references to sources that were not
  retrieved. They do **not** prove that a source supports a claim.
- The source list enables manual verification against the original papers.
- Themes are computational clusters named from their strongest terms.
- Low theme counts do not establish scientific research gaps.
- A sampled corpus cannot substitute for a systematic review.

Read [the validation plan](docs/VALIDATION.md),
[the pilot benchmark](evaluation/README.md) and
[the human usability protocol](evaluation/USABILITY.md) before making quality claims.
Independent expert relevance/claim review and actual participant sessions must
be reported separately from automated tests or local-model screening.

## Data and architecture

| Path | Purpose |
|---|---|
| `veri_toplama/main.py` | FastAPI application and retrieval/report endpoints |
| `veri_toplama/ollama_service.py` | Local model status, query translation and generation |
| `veri_toplama/evidence.py` | Citation-ID checks; not an entailment classifier |
| `veri_toplama/collect.py` | Collection, deduplication and transactional checkpoints |
| `veri_toplama/index_corpus.py` | Incremental embeddings and theme generation |
| `veri_toplama/static/`, `templates/` | English-first bilingual interface and themes |
| `evaluation/` | Fixed pilot questions, comparison runner and review protocol |
| `veri_toplama/veriler/corpus.sqlite3` | Local records, identifiers and checkpoints |
| `veri_toplama/veriler/makaleler_tum_kaynaklar.csv` | Local CSV export |
| `veri_toplama/veriler/collection_summary.json` | Source, topic and publication-year counts |
| `veri_toplama/veriler/collection_run.json` | Most recent collection result and API errors |
| `veri_toplama/chromadb_data/` | Persistent cosine vector index |
| `veri_toplama/analiz/temalar.json` | Computed themes |
| `veri_toplama/kaynaklar/` | Legacy compatibility clients and modular providers |

The embedding model is `sentence-transformers/all-MiniLM-L6-v2`.
Runtime/index compatibility should be checked after dependency upgrades.
Local data, model files, raw evaluation excerpts and `.env` are excluded from Git.

## API

| Endpoint | Input or result |
|---|---|
| `GET /api/health` | Application health and corpus counts |
| `GET /api/llm/status` | Ollama availability and configured model |
| `POST /api/search` | `query`, `n_results` (1–100), `language` (`en` / `tr`) |
| `POST /api/generate-report` | `topic`, `n_papers` (1–20), `language` (`en` / `tr`) |
| `GET /api/themes`, `/api/theme/{id}` | Theme distribution/details |
| `GET /api/statistics`, `/api/timeline`, `/api/sources` | Corpus distributions |
| `GET /api/research-gaps` | Descriptive theme-count threshold comparison |

Both search and report requests default to English. Existing explicit browser
language choices are respected. Reports return the model, language, actual
reviewed-paper count, stable paper IDs and numbered source metadata.
Missing models, timeouts, incomplete generation or invalid citation identities
are not displayed as successful reports.

## Tests and evaluation

```bash
python -m pip install -r requirements-dev.txt
python -m pytest veri_toplama/tests -q
node --test veri_toplama/tests/frontend.test.cjs
python -m pip check
python -m flake8 veri_toplama --select=E9,F63,F7,F82 --count
```

Automated tests use fixtures and do not require live harvesting or a model
download. Actual corpus/Ollama/browser checks are separate integration checks.
A passing suite does not mean exhaustive branch coverage or scientifically
validated generated content.

Run the development retrieval pilot with a populated corpus and local Ollama:

```bash
python -m evaluation.run_pilot --judge
# Resume interrupted machine screening without rerunning retrieval:
python -m evaluation.run_pilot --judge --resume
```

The pilot compares semantic retrieval with a TF-IDF lexical baseline on fixed
questions. Machine grades are provisional, not an expert-validated gold standard.
Incomplete judgments must be disclosed rather than silently counted as success.
Raw excerpts and grades remain in the ignored `evaluation/runs/` directory.

## Limitations

- Titles, abstracts and metadata are collected; full papers are not downloaded.
  Abstracts shorter than 200 characters are excluded.
- Query/year quotas, API failures and source coverage affect the sample.
  The corpus is predominantly PubMed; it is not balanced across sources.
- Source publication years may differ from first online publication dates.
- Approximate title matches and preprint/published versions with separate DOIs
  are not guaranteed to be merged.
- arXiv preprints may not be peer reviewed.
- Local-model judgments and reports can be wrong. Review source support and
  uncertainty before using them in academic work.
- This tool is not for diagnosis, treatment or clinical decision-making.
- Abstract/metadata redistribution rights vary by source. A software license,
  does not relicense third-party publications or model weights.

## Public-release preparation

See [the local assessment](docs/ASSESSMENT.md), [the release checklist](docs/RELEASE_CHECKLIST.md) and [security notes](SECURITY.md).
The public-release decision is separate from passing local tests. Do not call
this project “production ready” or claim validated medical/search accuracy
without the corresponding evidence.

**Code license:** [MIT](LICENSE). Third-party article content and model weights
retain their own licenses; see [the starter attribution notice](data/README.md).

## Next improvements

Year/source filters, saved paper collections, BibTeX/RIS exports, saved searches,
and side-by-side report comparison. Quality evaluation takes priority over
expanding the corpus solely to increase its size.
