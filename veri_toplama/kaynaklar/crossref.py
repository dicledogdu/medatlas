import requests
import time

def fetch_from_crossref(query, limit=200):
    base_url = "https://api.crossref.org/v1/works"
    records = []
    offset = 0
    
    while len(records) < limit:
        size = min(50, limit - len(records))
        params = {
            "query": query,
            "rows": size,
            "offset": offset,
            "sort": "updated",
            "order": "desc"
        }
        
        try:
            r = requests.get(base_url, params=params, timeout=15)
            r.raise_for_status()
            data = r.json()
        except:
            break
        
        items = data.get("message", {}).get("items", [])
        if not items:
            break
        
        for item in items:
            authors = "; ".join([f"{a.get('family', '')} {a.get('given', '')}".strip() for a in (item.get("author", []) or [])[:5]])
            
            year = None
            if item.get("published-online"):
                year = item["published-online"]["date-parts"][0][0]
            elif item.get("created"):
                year = item["created"]["date-parts"][0][0]
            
            abstract = item.get("abstract", "")[:500] if item.get("abstract") else ""
            
            rec = {
                "source": "crossref",
                "title": item.get("title", ""),
                "year": year,
                "abstract": abstract,
                "authors": authors,
                "journal_or_conference": item.get("container-title", ""),
                "doi": item.get("DOI"),
                "url": item.get("URL"),
            }
            records.append(rec)
        
        print(f"  Offset {offset}: {len(records)}")
        offset += size
        time.sleep(1)
    
    print(f"CrossRef done: {len(records)}")
    return records
