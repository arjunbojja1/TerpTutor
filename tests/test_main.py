from backend.main import retrieve


def test_retrieve_matching_topic_returns_content():
    result = retrieve("What is TCP/IP in networking?")
    assert result != ""
    assert "TCP" in result or "networking" in result.lower() or "OSI" in result


def test_retrieve_no_match_returns_empty_string():
    result = retrieve("zxqwerty gibberish foobar")
    assert result == ""


def test_retrieve_stop_words_only_returns_empty_string():
    result = retrieve("what is the a an")
    assert result == ""


def test_retrieve_returns_at_most_two_topics():
    result = retrieve("python networking functions routing")
    has_python = any(p in result for p in ["Python", "functions", "def", "list"])
    has_networking = any(p in result for p in ["TCP", "OSI", "routing", "DNS"])
    assert has_python and has_networking


def test_retrieve_strips_punctuation():
    result = retrieve("networking?")
    assert result != ""


def test_retrieve_returns_string():
    assert isinstance(retrieve("algorithms sorting"), str)


# ---------------------------------------------------------------------------
# POST /ask endpoint
# ---------------------------------------------------------------------------

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.main import app

_client = TestClient(app)


def _mock_response(text: str) -> MagicMock:
    mock = MagicMock()
    mock.content = [MagicMock(text=text)]
    return mock


def test_ask_returns_200_with_answer_field():
    with patch(
        "backend.main.anthropic_client.messages.create",
        return_value=_mock_response("TCP/IP overview."),
    ):
        resp = _client.post("/ask", json={"question": "What is TCP/IP?"})
    assert resp.status_code == 200
    assert resp.json() == {"answer": "TCP/IP overview."}


def test_ask_rejects_empty_question():
    resp = _client.post("/ask", json={"question": ""})
    assert resp.status_code == 422


def test_ask_rejects_question_over_500_chars():
    resp = _client.post("/ask", json={"question": "a" * 501})
    assert resp.status_code == 422


def test_ask_injects_retrieved_context_into_system_prompt():
    captured: list[dict] = []

    def capture(**kwargs):
        captured.append(kwargs)
        return _mock_response("hint only")

    with patch("backend.main.anthropic_client.messages.create", side_effect=capture):
        _client.post("/ask", json={"question": "What is TCP/IP?"})

    assert len(captured) == 1
    system = captured[0]["system"]
    assert "<class_materials>" in system
    assert any(term in system for term in ["TCP", "OSI", "routing", "DNS"])
    # User turn should be the bare question only
    assert captured[0]["messages"][0]["content"] == "What is TCP/IP?"


def test_ask_sends_empty_context_marker_when_no_match():
    captured: list[dict] = []

    def capture(**kwargs):
        captured.append(kwargs)
        return _mock_response("not covered")

    with patch("backend.main.anthropic_client.messages.create", side_effect=capture):
        _client.post("/ask", json={"question": "zxqwerty gibberish foobar"})

    system = captured[0]["system"]
    assert "(none)" in system
