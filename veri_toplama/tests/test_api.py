"""Yeni kurulum ve API hata durumları; model indirme veya Ollama gerektirmez."""

import asyncio
import importlib

import httpx
import pytest


@pytest.fixture(scope="module")
def backend(tmp_path_factory):
    import os

    previous = os.environ.get("CHROMADB_PATH")
    os.environ["CHROMADB_PATH"] = str(tmp_path_factory.mktemp("chroma"))
    module = importlib.import_module("veri_toplama.main")
    previous_themes = module.tema_data
    module.tema_data = []
    yield module
    module.tema_data = previous_themes
    if previous is None:
        os.environ.pop("CHROMADB_PATH", None)
    else:
        os.environ["CHROMADB_PATH"] = previous


def request(backend, method, path, **kwargs):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=backend.app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def test_empty_install_health(backend):
    response = request(backend, "GET", "/api/health")
    assert response.status_code == 200
    assert response.json()["papers"] == 0
    assert response.json()["themes"] == 0
    assert response.json()["data_ready"] is False


@pytest.mark.parametrize(
    "path", ["/", "/static/app.js", "/static/styles.css", "/static/favicon.svg"]
)
def test_assets_from_repo_root(backend, path):
    assert request(backend, "GET", path).status_code == 200


def test_static_cannot_read_backend(backend):
    response = request(backend, "GET", "/static/%2e%2e/main.py")
    assert response.status_code == 404


def test_empty_search_skips_model_download(backend, monkeypatch):
    def unavailable():
        pytest.fail("Boş veritabanında model yüklenmemeli")

    monkeypatch.setattr(backend, "get_embedding_model", unavailable)
    response = request(backend, "POST", "/api/search", json={"query": "healthcare"})
    assert response.status_code == 200
    assert response.json()["results"] == []


def test_empty_report_explains_missing_data(backend):
    response = request(backend, "POST", "/api/generate-report", json={"topic": "AI"})
    assert response.status_code == 409


@pytest.mark.parametrize("count", [0, -1, 101, None])
def test_report_count_validation(backend, count):
    response = request(
        backend, "POST", "/api/generate-report", json={"topic": "AI", "n_papers": count}
    )
    assert response.status_code == 422


def test_embedding_unavailable_stays_503(backend, monkeypatch):
    monkeypatch.setattr(backend.collection.__class__, "count", lambda self: 1)
    monkeypatch.setattr(backend, "get_embedding_model", lambda: None)
    response = request(backend, "POST", "/api/search", json={"query": "healthcare"})
    assert response.status_code == 503


def test_timeline_keeps_all_actual_metadata_years(backend, monkeypatch):
    monkeypatch.setattr(backend.collection.__class__, "count", lambda self: 2)
    monkeypatch.setattr(
        backend.collection.__class__,
        "get",
        lambda self, **kwargs: {"metadatas": [{"year": 1993}, {"year": 2027}]},
    )
    response = request(backend, "GET", "/api/timeline")
    assert response.status_code == 200
    assert response.json()["timeline"] == {"1993": 1, "2027": 1}


@pytest.mark.parametrize(
    "path,body",
    [
        ("/api/search", {"query": "cancer", "language": "de"}),
        ("/api/generate-report", {"topic": "cancer", "language": "de"}),
    ],
)
def test_language_is_validated(backend, path, body):
    assert request(backend, "POST", path, json=body).status_code == 422


def test_turkish_search_embeds_translated_query(backend, monkeypatch):
    import numpy as np

    class Model:
        def encode(self, texts):
            assert texts == ["Cancer diagnosis"]
            return np.array([[1.0, 0.0, 0.0]])

    class LLM:
        def translate_query(self, text):
            assert text == "kanser tanısı"
            return "Cancer diagnosis"

    monkeypatch.setattr(backend, "get_embedding_model", lambda: Model())
    monkeypatch.setattr(backend, "get_llm_model", lambda: LLM())
    monkeypatch.setattr(backend.collection.__class__, "count", lambda self: 1)
    monkeypatch.setattr(
        backend.collection.__class__,
        "query",
        lambda self, **kw: {
            "ids": [["doc"]],
            "documents": [["Evidence"]],
            "distances": [[0.2]],
            "metadatas": [[{"title": "Study", "year": 2025}]],
        },
    )
    response = request(
        backend,
        "POST",
        "/api/search",
        json={"query": "kanser tanısı", "language": "tr"},
    )
    assert response.status_code == 200
    assert response.json()["translated_query"] == "Cancer diagnosis"
    assert response.json()["total"] == 1


@pytest.mark.parametrize("language", ["tr", "en"])
def test_report_has_actual_sources_and_selected_language(
    backend, monkeypatch, language
):
    import numpy as np

    class Model:
        def encode(self, texts):
            return np.array([[1.0, 0.0, 0.0]])

    class LLM:
        model = "test:model"

        def translate_query(self, text):
            return "Cancer diagnosis"

        def invoke(self, prompt, max_tokens):
            assert ("Turkish" if language == "tr" else "English") in prompt
            assert "Only 1 retrieved papers" in prompt
            assert "[1] Evidence study (2025)" in prompt
            return "Evidence [1]"

    monkeypatch.setattr(backend, "get_embedding_model", lambda: Model())
    monkeypatch.setattr(backend, "get_llm_model", lambda: LLM())
    monkeypatch.setattr(backend.collection.__class__, "count", lambda self: 1)
    monkeypatch.setattr(
        backend.collection.__class__,
        "query",
        lambda self, **kw: {
            "ids": [["doc"]],
            "documents": [["Evidence from the study"]],
            "distances": [[0.2]],
            "metadatas": [
                [
                    {
                        "title": "Evidence study",
                        "year": 2025,
                        "url": "https://example.org/study",
                        "source": "pubmed",
                    }
                ]
            ],
        },
    )
    response = request(
        backend,
        "POST",
        "/api/generate-report",
        json={"topic": "cancer", "language": language, "n_papers": 3},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["language"] == language and body["related_papers"] == 1
    assert body["citations"][0]["title"] == "Evidence study"


def test_unavailable_llm_keeps_report_out_of_500(backend, monkeypatch):
    monkeypatch.setattr(backend.collection.__class__, "count", lambda self: 1)
    monkeypatch.setattr(backend, "get_llm_model", lambda: None)
    response = request(
        backend,
        "POST",
        "/api/generate-report",
        json={"topic": "cancer", "language": "en"},
    )
    assert response.status_code == 503
    assert "Ollama" in response.json()["detail"]


def test_llm_status_does_not_generate_text(backend, monkeypatch):
    monkeypatch.setattr(
        backend.LocalOllama,
        "status",
        lambda self: {"available": True, "model": "test:model", "state": "ready"},
    )
    response = request(backend, "GET", "/api/llm/status")
    assert response.status_code == 200 and response.json()["model"] == "test:model"


def test_cors_rejects_foreign_browser_origins(backend):
    headers = {
        "Origin": "https://unrelated.example",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    response = request(backend, "OPTIONS", "/api/search", headers=headers)
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
    headers["Origin"] = "http://localhost:8000"
    response = request(backend, "OPTIONS", "/api/search", headers=headers)
    assert response.status_code == 200


def test_embedded_database_management_is_not_exposed(backend):
    for path in ("/api/v1/tenants", "/api/v2/tenants", "/api/v1/collections"):
        assert request(backend, "GET", path).status_code == 404
    assert (
        backend.chroma_client.get_settings().chroma_api_impl
        != "chromadb.api.fastapi.FastAPI"
    )
