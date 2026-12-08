"""Installation integrity and preservation tests; no model/network required."""

import gzip
import hashlib
import json
import sqlite3

import chromadb
import numpy as np
import pytest

from veri_toplama.starter import install_starter, validate_bundle
from veri_toplama.index_corpus import MODEL, MODEL_REVISION


@pytest.fixture
def bundle(tmp_path):
    folder = tmp_path / "packet"
    folder.mkdir()
    record = {
        "paper_id": "starter-1",
        "source": "pubmed",
        "sources": ["pubmed"],
        "source_id": "123",
        "pmid": "123",
        "title": "Example health study",
        "abstract": "A scientific abstract. " * 15,
        "authors": "Example A.",
        "year": 2026,
        "url": "https://europepmc.org/articles/PMC123",
        "license": "CC BY",
        "license_source_url": "https://europepmc.org/articles/PMC123",
        "changes": "Whitespace normalized.",
        "topics": ["health"],
    }
    (folder / "papers.jsonl.gz").write_bytes(
        gzip.compress((json.dumps(record) + "\n").encode())
    )
    vectors = np.zeros((1, 384), dtype=np.float32)
    vectors[0, 0] = 1
    np.save(folder / "embeddings.npy", vectors)
    (folder / "temalar.json").write_text(
        json.dumps({"total_documents": 1, "topics": [{"documents": 1}]})
    )
    rehash(folder)
    return folder


def rehash(folder):
    files = {}
    for name in ["papers.jsonl.gz", "embeddings.npy", "temalar.json"]:
        b = (folder / name).read_bytes()
        files[name] = {"sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}
    (folder / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "count": 1,
                "embedding_model": MODEL,
                "embedding_revision": MODEL_REVISION,
                "files": files,
            }
        )
    )


def collection(tmp_path):
    return chromadb.PersistentClient(
        path=str(tmp_path / "index")
    ).get_or_create_collection("health_papers", metadata={"hnsw:space": "cosine"})


def test_first_install_and_repeated_start_preserve_records(tmp_path, bundle):
    c = collection(tmp_path)
    db, themes = tmp_path / "corpus.sqlite3", tmp_path / "themes.json"
    assert install_starter(c, db, themes, bundle)["state"] == "installed"
    assert c.count() == 1 and json.loads(themes.read_text())["total_documents"] == 1
    with sqlite3.connect(db) as conn:
        p = json.loads(conn.execute("select payload from papers").fetchone()[0])
        assert p["license"] == "CC BY"
        assert conn.execute("select count(*) from identifiers").fetchone()[0] > 0
    before = db.read_bytes()
    assert install_starter(c, db, themes, bundle)["state"] == "existing_data_preserved"
    assert db.read_bytes() == before and c.count() == 1


def test_existing_corpus_blocks_install_even_when_index_empty(tmp_path, bundle):
    c = collection(tmp_path)
    db = tmp_path / "corpus.sqlite3"
    db.write_bytes(b"existing user data")
    assert (
        install_starter(c, db, tmp_path / "themes.json", bundle)["state"]
        == "existing_data_preserved"
    )
    assert c.count() == 0 and db.read_bytes() == b"existing user data"


def test_corrupt_packet_fails_before_writes(tmp_path, bundle):
    (bundle / "embeddings.npy").write_bytes(b"corrupt")
    c = collection(tmp_path)
    db = tmp_path / "corpus.sqlite3"
    with pytest.raises(ValueError, match="checksum"):
        install_starter(c, db, tmp_path / "themes.json", bundle)
    assert c.count() == 0 and not db.exists()


def test_nonfinite_vectors_rejected_even_with_updated_checksum(bundle):
    np.save(bundle / "embeddings.npy", np.full((1, 384), np.nan, dtype=np.float32))
    rehash(bundle)
    with pytest.raises(ValueError, match="embedding array"):
        validate_bundle(bundle)


def test_unclear_rights_rejected(bundle):
    p = json.loads(gzip.decompress((bundle / "papers.jsonl.gz").read_bytes()))
    p["license"] = "unknown"
    (bundle / "papers.jsonl.gz").write_bytes(gzip.compress(json.dumps(p).encode()))
    rehash(bundle)
    with pytest.raises(ValueError, match="rights"):
        validate_bundle(bundle)


def test_actual_bundled_packet_is_consistent():
    from veri_toplama.starter import BUNDLE

    m, records, vectors, themes = validate_bundle(BUNDLE)
    assert m["count"] == 2000 and vectors.shape == (2000, 384)
    assert len(themes["topics"]) == 10
    assert all(p["license"] == "CC BY" for p in records)
