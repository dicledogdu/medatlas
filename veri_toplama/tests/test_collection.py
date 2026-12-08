import json
import pytest
from veri_toplama.collect import Corpus, API


def paper(source="pubmed", **changes):
    value = {
        "source": source,
        "source_id": "123",
        "pmid": "123" if source == "pubmed" else "",
        "title": "Clinical research in cardiovascular disease and diabetes",
        "abstract": "Patients with cardiovascular disease were studied. " * 10,
        "year": 2025,
        "doi": "10.1234/example",
    }
    value.update(changes)
    return value


def test_dedup_merges_sources_and_preserves_longer_abstract(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    with c.db:
        assert c.add(paper(), "cardiology") == "added"
        assert (
            c.add(
                paper(
                    "crossref",
                    doi="https://doi.org/10.1234/EXAMPLE",
                    abstract="A clinical abstract. " * 50,
                ),
                "metabolic",
            )
            == "duplicate"
        )
    assert c.count() == 1
    payload = json.loads(c.db.execute("SELECT payload FROM papers").fetchone()[0])
    assert payload["sources"] == ["crossref", "pubmed"]
    assert payload["topics"] == ["cardiology", "metabolic"]
    assert len(payload["abstract"]) > 900
    c.db.close()


def test_titles_deduplicate_without_doi(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    with c.db:
        c.add(paper(doi=""), "health")
        assert (
            c.add(
                paper(
                    "arxiv",
                    source_id="2501.00001v2",
                    doi="",
                    title="CLINICAL research in cardiovascular disease & diabetes",
                ),
                "health",
            )
            == "added"
        )
        # Başlık aynı olduğunda farklı kaynak kimliği birleştirilir.
        assert c.add(paper("crossref", doi=""), "health") == "duplicate"
    assert c.count() == 2
    c.db.close()


def test_reject_missing_abstract(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    assert c.add(paper(abstract=""), "health") == "rejected"
    assert c.count() == 0
    c.db.close()


def test_checkpoint_and_export_survive_restart(tmp_path):
    db = tmp_path / "corpus.sqlite3"
    c = Corpus(db)
    state = {"cursor": "next", "seen": 1, "complete": False}
    c.save_page("job", state, [paper()], "health", 100)
    c.db.close()
    c = Corpus(db)
    assert c.checkpoint("job") == state
    summary = c.export(tmp_path)
    assert summary["unique_papers"] == 1
    assert (tmp_path / "makaleler_tum_kaynaklar.csv").read_text().count(
        "Patients"
    ) == 10
    c.db.close()


def test_bridge_dedup_merges_two_existing_rows(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    with c.db:
        c.add(paper(doi="10.1/a"), "a")
        c.add(
            paper(
                "arxiv",
                title="Another very long clinical research title on cancer",
                doi="10.1/b",
            ),
            "b",
        )
        c.add(
            paper(
                doi="10.1/a",
                title="Another very long clinical research title on cancer",
            ),
            "c",
        )
    assert c.count() == 1
    assert (
        len(c.db.execute("SELECT DISTINCT paper_id FROM identifiers").fetchall()) == 1
    )
    c.db.close()


def test_failed_page_does_not_advance_checkpoint(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    with pytest.raises(KeyError):
        c.save_page(
            "job",
            {"cursor": "next"},
            [
                paper(),
                {
                    "title": "A sufficiently long clinical paper title",
                    "abstract": "a" * 300,
                },
            ],
            "health",
            100,
        )
    assert c.count() == 0
    assert c.checkpoint("job")["cursor"] == "*"
    c.db.close()


def test_crossref_keeps_full_clean_abstract(monkeypatch):
    api = API()
    abstract = (
        "<jats:p>Clinical patient study. " + "Full abstract text. " * 100 + "</jats:p>"
    )

    class CrossrefResponse:
        def json(self):
            return {
                "message": {
                    "items": [
                        {
                            "title": ["Health research"],
                            "abstract": abstract,
                            "DOI": "10.1/a",
                            "published": {"date-parts": [[2025]]},
                        }
                    ],
                    "next-cursor": "next",
                }
            }

    monkeypatch.setattr(api, "get", lambda *a, **kw: CrossrefResponse())
    records, cursor, count = api.crossref("health", "*", 1, "2015-01-01", "2026-12-08")
    assert len(records[0]["abstract"]) > 1000
    assert "<jats:" not in records[0]["abstract"]
    assert cursor == "next" and count == 1


def test_target_in_middle_of_page_is_replayable(tmp_path):
    c = Corpus(tmp_path / "corpus.sqlite3")
    other = paper(
        source_id="456",
        pmid="456",
        doi="10.1/other",
        title="A second distinct study of clinical oncology and cancer",
    )
    c.save_page(
        "job",
        {"cursor": "next", "seen": 2, "complete": False},
        [paper(), other],
        "health",
        1,
    )
    assert c.count() == 1
    assert c.checkpoint("job")["cursor"] == "*"
    assert c.checkpoint("job")["seen"] == 0
    c.save_page(
        "job",
        {"cursor": "next", "seen": 2, "complete": False},
        [paper(), other],
        "health",
        2,
    )
    assert c.count() == 2
    c.db.close()


def test_html_entities_do_not_leave_executable_markup():
    from veri_toplama.collect import text

    assert "<img" not in text("&lt;img src=x onerror=alert(1)&gt;Health research")


def test_balanced_parallel_collection_respects_target(tmp_path, monkeypatch):
    import veri_toplama.collect as collector

    monkeypatch.setattr(collector, "TOPICS", {"health": "health"})

    def response(self, query, cursor, size):
        year = "2025" if "2025-01-01" in query else "2026"
        records = [
            paper(
                source_id=year + str(i),
                pmid=year + str(i),
                doi=f"10.1/{year}/{i}",
                title=f"Clinical health research in year {year} sample {i}",
            )
            for i in range(size)
        ]
        return records, "next", len(records)

    monkeypatch.setattr(collector.API, "europepmc", response)
    c = Corpus(tmp_path / "corpus.sqlite3")
    assert collector.balanced_pubmed(c, 10, 2025, "2026-12-08") == []
    assert c.count() == 10
    c.db.close()


def test_separate_collectors_share_atomic_target(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    path = tmp_path / "shared.sqlite3"
    c = Corpus(path)
    c.db.close()
    barrier = Barrier(2)

    def worker(group):
        corpus = Corpus(path)
        records = [
            paper(
                source_id=f"{group}-{i}",
                pmid=f"{group}-{i}",
                doi=f"10.1/{group}/{i}",
                title=f"Clinical research in group {group} disease sample {i}",
            )
            for i in range(10)
        ]
        barrier.wait()
        corpus.save_page(
            str(group),
            {"cursor": "next", "seen": 10, "complete": False},
            records,
            "health",
            10,
        )
        corpus.db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(worker, [1, 2]))
    c = Corpus(path)
    assert c.count() == 10
    c.db.close()
