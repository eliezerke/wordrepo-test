import requests

import app as app_module
from dictionary import th


def test_word_suggestions_uses_prefix_and_deduplicates(monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return [
                {"word": "serendipity"},
                {"word": "serene"},
                {"word": "Serendipity"},
                {"word": "humid"},
            ]

    def fake_get(url, *, params, timeout):
        assert url == th.DATAMUSE_URL
        assert params == {"sp": "sere*", "max": th.MAX_SUGGESTIONS}
        assert timeout == th.REQUEST_TIMEOUT
        return Response()

    monkeypatch.setattr(th.requests, "get", fake_get)

    assert th.word_suggestions("sere") == ["serendipity", "serene"]


def test_suggest_route_returns_suggestions_and_skips_short_queries(monkeypatch):
    app = app_module.create_app()
    client = app.test_client()
    requested = []
    monkeypatch.setattr(
        app_module,
        "word_suggestions",
        lambda prefix: requested.append(prefix) or ["serendipity"],
    )

    response = client.get("/api/suggest?q=ser")
    assert response.status_code == 200
    assert response.json == {"suggestions": ["serendipity"]}
    assert requested == ["ser"]

    assert client.get("/api/suggest?q=s").json == {"suggestions": []}
    assert requested == ["ser"]


def test_suggest_route_surfaces_upstream_errors(monkeypatch):
    app = app_module.create_app()
    monkeypatch.setattr(
        app_module,
        "word_suggestions",
        lambda _prefix: (_ for _ in ()).throw(requests.ConnectionError()),
    )

    response = app.test_client().get("/api/suggest?q=ser")

    assert response.status_code == 502
    assert response.json == {
        "status": "error",
        "message": "Suggestions are unavailable right now.",
    }
