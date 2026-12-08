import pytest
from evaluation.metrics import retrieval_metrics
from veri_toplama.evidence import citation_ids, validate_citations


def test_citation_groups_ranges_and_unknown_sources():
    assert citation_ids('Evidence [1, 3] and [2–4].') == {1, 2, 3, 4}
    assert validate_citations('Evidence [1-3].', 3) == [1, 2, 3]
    for report in ['No citations.', 'Unknown [4].', 'Reverse [3-1].', 'Zero [0].']:
        with pytest.raises(ValueError):
            validate_citations(report, 3)


def test_precision_does_not_turn_unknown_grades_into_success():
    assert retrieval_metrics(['a', 'b'], {'a':2}) == {'complete':False}
    result=retrieval_metrics(['a','b','c','d','e'], {'a':1,'b':2,'c':0,'d':2,'e':0})
    assert result['direct_precision_at_5']==.4
    assert result['partial_or_direct_at_5']==.6
    assert result['reciprocal_rank']==.5
    assert retrieval_metrics([], {})['direct_precision_at_5']==0


def test_invalid_grade_is_rejected():
    with pytest.raises(ValueError):
        retrieval_metrics(['a'], {'a':3})
