"""Verify and install the bundled starter without replacing an existing corpus.

The repository download includes the packet; no unconfigured remote URL or
pickle/native database snapshot is trusted. Model weights download separately.
"""

import gzip
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

import numpy as np

try:
    from .collect import identifiers
    from .index_corpus import MODEL, MODEL_REVISION, content_hash, document
except ImportError:
    from collect import identifiers
    from index_corpus import MODEL, MODEL_REVISION, content_hash, document

BUNDLE = Path(__file__).resolve().parents[1] / "data/starter"
FILES = {"papers.jsonl.gz", "embeddings.npy", "temalar.json"}


def validate_bundle(bundle):
    bundle = Path(bundle)
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or set(manifest.get("files", {})) != FILES:
        raise ValueError("Unsupported starter manifest")
    if (
        manifest.get("embedding_model") != MODEL
        or manifest.get("embedding_revision") != MODEL_REVISION
    ):
        raise ValueError("Starter embedding model does not match the application")
    for name in FILES:
        b = (bundle / name).read_bytes()
        spec = manifest["files"][name]
        if len(b) != spec["bytes"] or hashlib.sha256(b).hexdigest() != spec["sha256"]:
            raise ValueError(f"Starter checksum mismatch: {name}")
    records = [
        json.loads(line)
        for line in gzip.decompress(
            (bundle / "papers.jsonl.gz").read_bytes()
        ).splitlines()
    ]
    count = manifest["count"]
    if not isinstance(count, int) or not 1 <= count <= 100000 or len(records) != count:
        raise ValueError("Starter record count mismatch")
    if len({p["paper_id"] for p in records}) != count:
        raise ValueError("Duplicate starter paper IDs")
    for p in records:
        if (
            p.get("license") != "CC BY"
            or not p.get("authors")
            or not p.get("license_source_url", "").startswith(
                "https://europepmc.org/articles/PMC"
            )
            or not p.get("title")
            or len(p.get("abstract", "")) < 200
        ):
            raise ValueError("Missing starter rights, attribution or article text")
    vectors = np.load(bundle / "embeddings.npy", allow_pickle=False)
    if (
        vectors.shape != (count, 384)
        or vectors.dtype != np.float32
        or not np.isfinite(vectors).all()
    ):
        raise ValueError("Invalid starter embedding array")
    if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-3):
        raise ValueError("Starter vectors must be normalized")
    themes = json.loads((bundle / "temalar.json").read_text(encoding="utf-8"))
    if (
        themes.get("total_documents") != count
        or sum(t["documents"] for t in themes.get("topics", [])) != count
    ):
        raise ValueError("Starter theme counts mismatch")
    return manifest, records, vectors, themes


def install_starter(collection, corpus_path, theme_path, bundle=BUNDLE):
    """Return a status; validation failures raise before any corpus is modified.

    Stop other MedAtlas processes before explicit installation. On first start,
    an existing index, corpus file or themes file always takes precedence.
    """
    corpus_path, theme_path = Path(corpus_path), Path(theme_path)
    if (collection.metadata or {}).get("medatlas_starter_pending"):
        raise RuntimeError(
            "Interrupted starter installation: restore or remove the incomplete starter index before retrying."
        )
    if collection.count() or corpus_path.exists() or theme_path.exists():
        return {"state": "existing_data_preserved", "papers": collection.count()}
    manifest, records, vectors, themes = validate_bundle(bundle)
    corpus_path.parent.mkdir(parents=True, exist_ok=True)
    theme_path.parent.mkdir(parents=True, exist_ok=True)
    # Stage files in their destination filesystem for atomic rename.
    fd, staged = tempfile.mkstemp(
        prefix="starter-", suffix=".tmp", dir=corpus_path.parent
    )
    os.close(fd)
    temp_db = Path(staged)
    temp_theme = None
    wrote_index = False
    installed_db = False
    installed_theme = False
    try:
        db = sqlite3.connect(temp_db)
        try:
            db.executescript(
                "CREATE TABLE papers (id TEXT PRIMARY KEY, payload TEXT NOT NULL); "
                "CREATE TABLE identifiers (key TEXT PRIMARY KEY, paper_id TEXT NOT NULL REFERENCES papers(id)); "
                "CREATE TABLE checkpoints (job TEXT PRIMARY KEY, payload TEXT NOT NULL);"
            )
            with db:
                for p in records:
                    db.execute(
                        "INSERT INTO papers VALUES (?,?)",
                        (p["paper_id"], json.dumps(p)),
                    )
                    for key in identifiers(dict(p)):
                        db.execute(
                            "INSERT OR IGNORE INTO identifiers VALUES (?,?)",
                            (key, p["paper_id"]),
                        )
        finally:
            db.close()
        fd, staged_theme = tempfile.mkstemp(
            prefix="starter-", suffix=".tmp", dir=theme_path.parent
        )
        os.close(fd)
        temp_theme = Path(staged_theme)
        temp_theme.write_text(json.dumps(themes, ensure_ascii=False), encoding="utf-8")
        # Recheck before writing; never replace an existing installation.
        if collection.count() or corpus_path.exists() or theme_path.exists():
            return {"state": "existing_data_preserved", "papers": collection.count()}
        collection.modify(
            metadata={
                **{
                    k: v
                    for k, v in (collection.metadata or {}).items()
                    if k != "hnsw:space"
                },
                "medatlas_starter_pending": True,
            }
        )
        wrote_index = True
        for offset in range(0, len(records), 256):
            batch = records[offset : offset + 256]
            metas = [
                {
                    "source": p["source"],
                    "sources": "; ".join(p["sources"]),
                    "year": p["year"],
                    "authors": p["authors"],
                    "title": p["title"],
                    "doi": p.get("doi", ""),
                    "url": p["url"],
                    "topics": "; ".join(p["topics"]),
                    "is_preprint": False,
                    "content_hash": content_hash(p),
                    "embedding_model": MODEL,
                    "corpus_managed": True,
                    "license": p["license"],
                    "license_source_url": p["license_source_url"],
                    "changes": p["changes"],
                }
                for p in batch
            ]
            collection.upsert(
                ids=[p["paper_id"] for p in batch],
                documents=[document(p) for p in batch],
                embeddings=vectors[offset : offset + len(batch)].tolist(),
                metadatas=metas,
            )
        temp_db.replace(corpus_path)
        installed_db = True
        temp_theme.replace(theme_path)
        installed_theme = True
        collection.modify(
            metadata={
                **{k: v for k, v in collection.metadata.items() if k != "hnsw:space"},
                "medatlas_starter_pending": False,
            }
        )
        return {"state": "installed", "papers": manifest["count"]}
    except Exception:
        if wrote_index:
            collection.delete(ids=[p["paper_id"] for p in records])
            collection.modify(
                metadata={
                    **{
                        k: v
                        for k, v in collection.metadata.items()
                        if k != "hnsw:space"
                    },
                    "medatlas_starter_pending": False,
                }
            )
        if installed_db:
            corpus_path.unlink(missing_ok=True)
        if installed_theme:
            theme_path.unlink(missing_ok=True)
        raise
    finally:
        temp_db.unlink(missing_ok=True)
        if temp_theme:
            temp_theme.unlink(missing_ok=True)
