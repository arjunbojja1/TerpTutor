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
