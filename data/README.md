# MedAtlas open-access starter

The `starter/` packet is included in the repository download. First startup
verifies its SHA-256 hashes and installs **2,000 records**, portable float32
MiniLM vectors and ten computed themes into an empty local installation.
It does not contain the separate 50,482-record private development corpus.

## Attribution and rights

These records were retrieved on 8 December 2026 using the official Europe PMC
REST API. Every included article has the explicit `cc by` license label in the
core API response; merely being free to read was not sufficient for inclusion.
Original authors retain copyright. Each JSONL record includes authors, title,
DOI/PMCID, original article URL, license label, evidence source and changes.
See each `license_source_url` for the applicable Creative Commons Attribution
license version and any article-specific exceptions. No CC BY version is guessed.
Abstract HTML was converted to plain text and whitespace normalized. Search
previews are shortened; clustering and vectors are computed from that text.
Attribution and original source/license links accompany search/report sources.

Article licenses are separate from the project's software license. Retain this
notice and the per-record attribution when copying this packet. The full local
PubMed/arXiv/Crossref development corpus has not been cleared for redistribution.
Model weights are not included; Hugging Face downloads MiniLM on first search.

Source and policy references:

- [Europe PMC copyright](https://europepmc.org/Copyright)
- [Europe PMC REST API](https://europepmc.org/RestfulWebService)
- [NCBI copyright notice](https://www.ncbi.nlm.nih.gov/home/about/policies/)
- [Crossref metadata and abstract rights](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/)

## Files and verification

`manifest.json` lists SHA-256, byte length, article count, query and embedding
identity. Hashes detect corruption; they are not an independent signature. Only
use a packet from a trusted checkout. The installer rejects inconsistent counts,
missing attribution, non-CC-BY labels and malformed/non-finite vectors. NumPy
loads with `allow_pickle=False`; no native Chroma snapshot is distributed.
The local Chroma index is built from portable vectors for the installed version.

To rebuild a new packet (network and model required):

```bash
python -m veri_toplama.build_starter --target 2000
```

The dated query in `build_starter.py` intentionally freezes the release cutoff.
Rebuilding may produce a different selection because upstream records change.
This is a convenience sample, not balanced or comprehensive literature coverage.
