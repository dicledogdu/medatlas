"""Transparent pilot metrics; unknown judgments never silently become relevance."""

from veri_toplama.evidence import citation_ids


def retrieval_metrics(ids, judgments, k=5):
    ranked = ids[:k]
    if any(pid not in judgments for pid in ranked):
        return {"complete": False}
    grades = [judgments[pid] for pid in ranked]
    if any(grade not in (0, 1, 2) for grade in grades):
        raise ValueError("Grades must be 0, 1 or 2")
    direct = [index for index, grade in enumerate(grades, 1) if grade == 2]
    return {
        "complete": True,
        "direct_precision_at_5": sum(g == 2 for g in grades) / k,
        "partial_or_direct_at_5": sum(g >= 1 for g in grades) / k,
        "reciprocal_rank": 1 / direct[0] if direct else 0,
    }
