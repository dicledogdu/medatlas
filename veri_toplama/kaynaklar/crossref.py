"""Eski çağrılar için Crossref istemcisi; kesilmemiş özet ve cursor sayfalama."""
from datetime import date
try:
    from ..collect import API
except ImportError:
    from collect import API


def fetch_from_crossref(query, limit=200):
    if limit < 0:
        raise ValueError('limit must be non-negative')
    api, records, cursor = API(), [], '*'
    while len(records) < limit:
        page, following, count = api.crossref(query, cursor, min(250, limit-len(records)), '1900-01-01', date.today().isoformat())
        records.extend(page)
        if not count or not following or following == cursor:
            break
        cursor = following
    return records[:limit]
