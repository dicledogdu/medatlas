import copy
import importlib
from pathlib import Path
import pytest


@pytest.mark.parametrize(
    "name",
    [
        "arxiv",
        "crossref",
        "pubmed",
        "config",
        "data_source",
        "embedding",
        "plugin_manager",
        "rag_llm",
        "topic_modeler",
    ],
)
def test_every_legacy_module_imports(name, monkeypatch, tmp_path):
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib"))
    assert importlib.import_module("veri_toplama.kaynaklar." + name)


def test_domain_configuration_switch_and_registration(monkeypatch):
    from veri_toplama.kaynaklar.config import ConfigManager, DomainType, HEALTH_CONFIG

    monkeypatch.setattr(ConfigManager, "_configs", dict(ConfigManager._configs))
    monkeypatch.setattr(ConfigManager, "_current_domain", DomainType.HEALTH)
    config = copy.deepcopy(HEALTH_CONFIG)
    config.domain = DomainType.PHYSICS
    ConfigManager.register_config(DomainType.PHYSICS, config)
    ConfigManager.set_domain(DomainType.PHYSICS)
    assert ConfigManager.get_config().domain == DomainType.PHYSICS
    assert ConfigManager.get_config_dict()["domain"] == "physics"
    assert "physics" in ConfigManager.list_available_domains()


def test_plugin_cache_distinguishes_model_configuration(monkeypatch):
    from veri_toplama.kaynaklar.plugin_manager import PluginManager, AbstractLLMProvider

    class Provider(AbstractLLMProvider):
        def __init__(self, model_name):
            super().__init__(model_name)

        def generate(self, *a, **kw):
            return self.model_name

        def summarize(self, *a, **kw):
            return self.model_name

        def is_available(self):
            return True, "ready"

    monkeypatch.setattr(PluginManager, "_llm_providers", {})
    monkeypatch.setattr(PluginManager, "_instances", {})
    monkeypatch.setattr(PluginManager, "_current_llm", None)
    PluginManager.register_llm_provider("test", Provider)
    a = PluginManager.load_llm_provider("test", model_name="one")
    b = PluginManager.load_llm_provider("test", model_name="two")
    assert a is not b
    assert PluginManager.load_llm_provider("test", model_name="one") is a
    assert PluginManager.get_llm_provider("test") is a
    with pytest.raises(ValueError):
        PluginManager.load_llm_provider("missing")


def test_aggregator_empty_small_limit_and_cross_source_duplicates():
    from veri_toplama.kaynaklar.data_source import (
        AbstractDataSource,
        MultiSourceAggregator,
        ResearchPaper,
    )

    class Source(AbstractDataSource):
        def fetch_papers(self, query, limit=100):
            self._update_metrics(True)
            return [
                ResearchPaper(
                    "Clinical study",
                    "Abstract",
                    "A",
                    2025,
                    self.source_name,
                    doi="https://doi.org/10.1/TEST",
                )
            ][:limit]

        def validate_connection(self):
            return True, "ready"

    assert MultiSourceAggregator([]).fetch_papers("health") == ([], {})
    sources = [Source("a"), Source("b")]
    papers, metrics = MultiSourceAggregator(sources).fetch_papers("health", limit=1)
    assert len(papers) == 1 and list(metrics) == ["a"]
    papers, metrics = MultiSourceAggregator(sources).fetch_papers("health", limit=2)
    assert len(papers) == 1
    assert papers[0].to_dict()["keywords"] == []


@pytest.mark.parametrize(
    "module,method", [("arxiv", "arxiv"), ("crossref", "crossref")]
)
def test_legacy_clients_share_full_abstracts_and_cursor_api(
    monkeypatch, module, method
):
    client = importlib.import_module("veri_toplama.kaynaklar." + module)
    abstract = "Clinical evidence. " * 100
    calls = []

    def page(self, query, cursor, size, *args):
        calls.append(cursor)
        return [{"title": "Clinical study", "abstract": abstract}], "next", 1

    monkeypatch.setattr(client.API, method, page)
    records = getattr(client, "fetch_from_" + module)("health", limit=2)
    assert len(records) == 2 and len(records[0]["abstract"]) > 500
    assert calls == ["*", "next"]


def test_pubmed_parser_handles_missing_records_and_preserves_authors():
    from veri_toplama.kaynaklar.pubmed import _parse_pubmed_data

    assert _parse_pubmed_data({}) == []
    data = {
        "PubmedArticle": [
            {
                "MedlineCitation": {
                    "PMID": "123",
                    "Article": {
                        "ArticleTitle": "Clinical study",
                        "Abstract": {"AbstractText": ["Background", "Findings"]},
                        "Journal": {
                            "Title": "Journal",
                            "JournalIssue": {"PubDate": {"Year": "2025"}},
                        },
                        "AuthorList": [{"LastName": "Smith", "Initials": "AB"}],
                    },
                }
            }
        ]
    }
    paper = _parse_pubmed_data(data)[0]
    assert paper["source_id"] == "123" and paper["authors"] == "Smith AB"
    assert paper["abstract"] == "Background Findings"


def test_legacy_topic_names_follow_keywords():
    from veri_toplama.kaynaklar.topic_modeler import HealthTopicModeler
    import pandas as pd

    model = HealthTopicModeler.__new__(HealthTopicModeler)
    model.df = pd.DataFrame({"abstract": ["clinical evidence"] * 3, "year": [2025] * 3})
    import numpy as np

    model.labels = np.array([0, 0, 0])
    model.topics = [
        {
            "id": 0,
            "doc_count": 3,
            "percentage": 100.0,
            "words": ["cardiac", "heart", "artery"],
        }
    ]
    assert model.analyze_themes()["topics"][0]["name"] == "cardiac / heart / artery"
    report = model.generate_report()
    assert "cardiac / heart / artery" in report
    assert "**2025**: 3 makale" in report
