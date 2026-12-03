"""Regression tests for copybook path-traversal injection (Finding 7)."""
import pytest
from analyzer.pipeline import AnalysisPipelineError, _resolve_copybook_source


def test_copybook_resolved_by_name_ignoring_traversal_prefix():
    """A traversal-prefixed key is matched by name component only."""
    source = "       01 WS-TEST PIC 9.\n"
    result = _resolve_copybook_source(
        "LOAN-RECORD.cpy",
        {"../../evil/LOAN-RECORD.cpy": source},
    )
    assert result == source


def test_ambiguous_copybook_collision_raises():
    """Two keys with the same Path.name must raise AnalysisPipelineError."""
    source = "       01 WS-TEST PIC 9.\n"
    with pytest.raises(AnalysisPipelineError, match="Ambiguous"):
        _resolve_copybook_source(
            "FOO.cpy",
            {"a/FOO.cpy": source, "b/FOO.cpy": source},
        )
