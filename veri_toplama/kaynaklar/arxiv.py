"""Eski çağrılar için arXiv istemcisi; ortak API ve hız sınırlarını kullanır."""
try:
    from ..collect import API
except ImportError:
    from collect import API


def fetch_from_arxiv(query, limit=200):
    if limit < 0:
        raise ValueError('limit must be non-negative')
    api, records, cursor = API(), [], '*'
    while len(records) < limit:
        page, following, count = api.arxiv(query, cursor, min(100, limit-len(records)))
        records.extend(page)
        if not count or not following or following == cursor:
            break
        cursor = following
    return records[:limit]
