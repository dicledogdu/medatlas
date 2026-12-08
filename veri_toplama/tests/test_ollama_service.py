import pytest
import requests
from veri_toplama.ollama_service import LocalOllama, OllamaError


class Response:
    status_code = 200

    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("test")


def test_status_distinguishes_missing_model_and_offline(monkeypatch):
    client = LocalOllama()
    monkeypatch.setattr(
        requests,
        "get",
        lambda *a, **kw: Response({"models": [{"name": "other:model"}]}),
    )
    assert client.status()["state"] == "model_missing"

    def offline(*args, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(requests, "get", offline)
    assert client.status()["state"] == "service_unavailable"


def test_chat_uses_configured_local_model_without_thinking(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "test:model")
    captured = {}

    def post(url, **kwargs):
        captured.update(kwargs["json"])
        return Response(
            {
                "message": {"content": "<think>internal</think>Evidence [1]"},
                "done_reason": "stop",
            }
        )

    monkeypatch.setattr(requests, "post", post)
    assert LocalOllama().invoke("research") == "Evidence [1]"
    assert captured["model"] == "test:model"
    assert captured["think"] is False and captured["stream"] is False


@pytest.mark.parametrize(
    "data,code",
    [
        ({"message": {"content": ""}}, "empty_response"),
        (
            {"message": {"content": "Partial report"}, "done_reason": "length"},
            "response_too_long",
        ),
    ],
)
def test_incomplete_reports_are_not_presented_as_complete(monkeypatch, data, code):
    monkeypatch.setattr(requests, "post", lambda *a, **kw: Response(data))
    with pytest.raises(OllamaError) as exc:
        LocalOllama().invoke("research")
    assert exc.value.code == code


def test_generation_timeout_is_explicit(monkeypatch):
    def timeout(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setattr(requests, "post", timeout)
    with pytest.raises(OllamaError) as exc:
        LocalOllama().invoke("research")
    assert exc.value.code == "timeout"


def test_query_translation_is_cached(monkeypatch):
    calls = []

    def post(*args, **kwargs):
        calls.append(1)
        return Response({"message": {"content": "Cancer diagnosis"}})

    monkeypatch.setattr(requests, "post", post)
    client = LocalOllama()
    assert client.translate_query("kanser tanısı") == "Cancer diagnosis"
    assert client.translate_query("kanser tanısı") == "Cancer diagnosis"
    assert len(calls) == 1


def test_report_heading_localization_leaves_evidence_unchanged():
    from veri_toplama.ollama_service import localize_report_headings

    text = "## Evidence Summary\nEvidence summary is a quoted phrase [1].\n## **Limitations**\nStudy limitations [2]."
    result = localize_report_headings(text, "tr")
    assert "## Kanıt özeti" in result and "## Sınırlılıklar" in result
    assert "Evidence summary is a quoted phrase [1]." in result
    assert "Study limitations [2]." in result
    assert "## Limitations" in localize_report_headings("## Sınırlılıklar", "en")


def test_structured_output_schema_is_sent_to_ollama(monkeypatch):
    captured={}
    def post(*args, **kwargs):
        captured.update(kwargs['json'])
        return Response({'message':{'content':'{"grade":2}'}})
    monkeypatch.setattr(requests,'post',post)
    schema={'type':'object','required':['grade']}
    LocalOllama().invoke('Grade this.',response_schema=schema)
    assert captured['format']==schema
