import json
from veri_toplama.collect import Corpus
from veri_toplama.index_corpus import build_themes, content_hash, document


def test_index_hash_changes_with_metadata():
    p = {"title": "Clinical AI", "abstract": "Patient data"}
    assert document(p) == "Clinical AI\n\nPatient data"
    assert content_hash(p) != content_hash({**p, "year": 2025})


def test_themes_cover_every_document_and_use_actual_keywords(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    groups = [
        ("cancer oncology tumor treatment", "oncology"),
        ("heart cardiovascular artery cardiac", "cardiology"),
        ("diabetes glucose insulin metabolic", "metabolic"),
    ]
    with c.db:
        for g, (words, name) in enumerate(groups):
            for i in range(12):
                c.add(
                    {
                        "source": "pubmed",
                        "source_id": f"{g}-{i}",
                        "title": f"Clinical research report number {g} {i} in {name}",
                        "abstract": (words + " patients clinical research results. ")
                        * 12,
                        "year": 2025,
                    },
                    name,
                )
    c.db.close()
    summary = build_themes(tmp_path / "corpus.sqlite3", tmp_path / "analiz", n_topics=3)
    assert summary["total_documents"] == 36
    assert sum(t["documents"] for t in summary["topics"]) == 36
    assert summary["total_topics"] == 3
    for topic in summary["topics"]:
        assert topic["name"] == " / ".join(topic["keywords"].split(", ")[:3])
    assert (
        json.loads((tmp_path / "analiz/temalar.json").read_text())["total_documents"]
        == 36
    )


def test_index_cleanup_preserves_unmanaged_documents(tmp_path):
    import chromadb
    from veri_toplama.index_corpus import prune_managed_index

    client = chromadb.EphemeralClient()
    collection = client.create_collection("test_index_cleanup")
    collection.add(
        ids=["current", "merged_away", "legacy"],
        embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        metadatas=[
            {"corpus_managed": True},
            {"corpus_managed": True},
            {"source": "legacy"},
        ],
    )
    assert prune_managed_index(collection, {"current"}) == 1
    assert set(collection.get()["ids"]) == {"current", "legacy"}
    client.delete_collection("test_index_cleanup")
