from src.generate import build_context


def test_build_context_includes_superseded_flag():
    hits = [{
        "text": "some policy text",
        "metadata": {
            "doc_id": "MERC-DTI_MAX-v1",
            "title": "Maximum Debt-to-Income Ratio",
            "investor": "Meridian Capital",
            "superseded_by": "MERC-DTI_MAX-v2",
        },
    }]
    context = build_context(hits)
    assert "[MERC-DTI_MAX-v1]" in context
    assert "SUPERSEDED BY MERC-DTI_MAX-v2" in context
    assert "some policy text" in context


def test_build_context_omits_superseded_flag_when_current():
    hits = [{
        "text": "current policy text",
        "metadata": {
            "doc_id": "MERC-DTI_MAX-v2",
            "title": "Maximum Debt-to-Income Ratio",
            "investor": "Meridian Capital",
            "superseded_by": "",
        },
    }]
    context = build_context(hits)
    assert "SUPERSEDED" not in context


def test_build_context_labels_firm_wide_bulletins():
    hits = [{
        "text": "bulletin text",
        "metadata": {
            "doc_id": "BUL-00-1",
            "title": "Flood Zone Determination Policy",
            "investor": "",
            "superseded_by": "",
        },
    }]
    context = build_context(hits)
    assert "(firm-wide)" in context
