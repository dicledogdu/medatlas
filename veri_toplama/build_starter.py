"""Build a redistributable CC BY-labelled starter, separate from private local data."""

import argparse
import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .collect import API, Corpus

ROOT = Path(__file__).resolve().parents[1]
QUERY = (
    'SRC:MED HAS_ABSTRACT:Y OPEN_ACCESS:Y LICENSE:"cc by" LANG:eng '
    "FIRST_PDATE:[2020-01-01 TO 2026-12-08] "
    '(cancer OR diabetes OR cardiovascular OR neurology OR "public health") '
    'NOT PUB_TYPE:"Retracted Publication"'
)


def build(output, target):
    api = API()
    cursor = "*"
    records = {}
    while len(records) < target:
        data = api.get(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            {
                "query": QUERY,
                "format": "json",
                "resultType": "core",
                "pageSize": min(1000, target - len(records)),
                "cursorMark": cursor,
            },
        ).json()
        items = data.get("resultList", {}).get("result", [])
        for item in items:
            # OA alone is insufficient. Reject every other/missing licence label.
            if item.get("license", "").strip().lower() != "cc by" or not item.get(
                "pmcid"
            ):
                continue
            from .collect import text

            title, abstract = text(item.get("title")), text(item.get("abstractText"))
            if len(title) < 10 or len(abstract) < 200:
                continue
            pmid = item.get("pmid")
            if not pmid:
                continue
            pid = hashlib.sha256(("pmid:" + pmid).encode()).hexdigest()[:32]
            records[pid] = {
                "paper_id": pid,
                "source": "pubmed",
                "sources": ["pubmed"],
                "retrieved_via": ["europepmc"],
                "source_id": pmid,
                "pmid": pmid,
                "pmcid": item["pmcid"],
                "doi": item.get("doi", ""),
                "title": title,
                "abstract": abstract,
                "year": int(item.get("pubYear") or 0),
                "authors": item.get("authorString", ""),
                "journal_or_conference": item.get("journalInfo", {})
                .get("journal", {})
                .get("title", ""),
                "url": "https://europepmc.org/articles/" + item["pmcid"],
                "topics": ["open_access_starter"],
                "is_preprint": False,
                "publication_type": item.get("pubTypeList", {}).get("pubType", []),
                "license": "CC BY",
                "license_evidence": "Europe PMC core API license field: cc by",
                "license_source_url": "https://europepmc.org/articles/" + item["pmcid"],
                "changes": "Abstract HTML converted to plain text; whitespace normalized.",
                "collected_at": datetime.now(timezone.utc).isoformat(),
            }
        print(f"Eligible records: {len(records)}/{target}", flush=True)
        nxt = data.get("nextCursorMark")
        if not items or not nxt or nxt == cursor:
            break
        cursor = nxt
    if len(records) < target:
        raise RuntimeError("Not enough eligible records; no partial release written")
    output.mkdir(parents=True, exist_ok=True)
    raw = "".join(
        json.dumps(p, ensure_ascii=False) + "\n" for p in records.values()
    ).encode()
    packed = gzip.compress(raw, mtime=0)
    (output / "papers.jsonl.gz").write_bytes(packed)
    manifest = {
        "schema_version": 1,
        "name": "MedAtlas open-access starter",
        "count": len(records),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "query": QUERY,
        "files": {
            "papers.jsonl.gz": {
                "sha256": hashlib.sha256(packed).hexdigest(),
                "bytes": len(packed),
            }
        },
        "rights": "CC BY as explicitly reported by Europe PMC for each article. Original authors retain copyright. See each license_source_url for the applicable version and any exceptions. No blanket license for the full private corpus.",
        "source": "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    # An isolated corpus is used only to precompute portable vectors/themes.
    corpus = Corpus(output / "build.sqlite3")
    with corpus.db:
        for p in records.values():
            corpus.db.execute(
                "INSERT INTO papers VALUES (?,?)", (p["paper_id"], json.dumps(p))
            )
    corpus.db.close()
    import numpy as np
    from sentence_transformers import SentenceTransformer
    from .index_corpus import MODEL, MODEL_REVISION, document, build_themes

    model = SentenceTransformer(
        MODEL,
        revision=MODEL_REVISION,
        trust_remote_code=False,
        cache_folder=str(ROOT / "veri_toplama/model_cache"),
        device="cpu",
    )
    papers = list(records.values())
    vectors = model.encode(
        [document(p) for p in papers],
        batch_size=64,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    np.save(output / "embeddings.npy", vectors.astype("float32"), allow_pickle=False)
    build_themes(output / "build.sqlite3", output, n_topics=10)
    for name in ("embeddings.npy", "temalar.json"):
        b = (output / name).read_bytes()
        manifest["files"][name] = {
            "sha256": hashlib.sha256(b).hexdigest(),
            "bytes": len(b),
        }
    manifest["embedding_model"] = MODEL
    manifest["embedding_revision"] = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    for p in output.glob("build.sqlite3*"):
        p.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/starter")
    parser.add_argument("--target", type=int, default=2000)
    args = parser.parse_args()
    build(args.output, args.target)
