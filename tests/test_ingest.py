from src.ingest import _split_sections


def test_split_sections_splits_on_headers():
    body = (
        "# Title\n\nintro text\n\n"
        "## Policy\n\npolicy text line 1\npolicy text line 2\n\n"
        "## Notes\n\nnote text\n"
    )
    sections = _split_sections(body)
    names = [name for name, _ in sections]
    assert names == ["header", "Policy", "Notes"]

    policy_text = dict(sections)["Policy"]
    assert "policy text line 1" in policy_text
    assert "policy text line 2" in policy_text


def test_split_sections_drops_empty_sections():
    body = "## Empty\n\n## Policy\n\nreal content\n"
    sections = _split_sections(body)
    names = [name for name, _ in sections]
    assert "Empty" not in names
    assert "Policy" in names
