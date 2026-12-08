import requests
import time
from urllib.parse import quote


def fetch_from_arxiv(query, limit=200):
    """
    arXiv API'den makale çeker.
    Ücretsiz, açık erişim, rate limit yok.
    """
    print(f"\n📚 arXiv: '{query}' araması yapılıyor...")
    
    base_url = "http://export.arxiv.org/api/query?"
    records = []
    start = 0
    page_size = 100

    while len(records) < limit:
        remaining = limit - len(records)
        this_page_size = min(page_size, remaining)

        try:
            # arXiv query format: cat:field AND (words OR other_words)
            search_query = f"cat:cs.CY AND ({query})"
            params = {
                "search_query": search_query,
                "start": start,
                "max_results": this_page_size,
                "sortBy": "submittedDate",
                "sortOrder": "descending"
            }

            url = base_url + "&".join([f"{k}={quote(str(v))}" for k, v in params.items()])
            res = requests.get(url, timeout=15)
            res.raise_for_status()

            # XML parse
            import xml.etree.ElementTree as ET
            root = ET.fromstring(res.content)

            entries = root.findall("{http://www.w3.org/2005/Atom}entry")
            if not entries:
                break

            for entry in entries:
                try:
                    title_elem = entry.find("{http://www.w3.org/2005/Atom}title")
                    summary_elem = entry.find("{http://www.w3.org/2005/Atom}summary")
                    published_elem = entry.find("{http://www.w3.org/2005/Atom}published")
                    id_elem = entry.find("{http://www.w3.org/2005/Atom}id")
                    
                    authors_elems = entry.findall("{http://www.w3.org/2005/Atom}author")
                    authors = "; ".join([a.find("{http://www.w3.org/2005/Atom}name").text 
                                        for a in authors_elems if a.find("{http://www.w3.org/2005/Atom}name") is not None])

                    # Yıl çıkart
                    year = None
                    if published_elem is not None:
                        year = int(published_elem.text.split("-")[0])

                    # arXiv ID'den URL oluştur
                    arxiv_id = id_elem.text.split("/abs/")[-1] if id_elem is not None else None
                    url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else None

                    record = {
                        "source": "arxiv",
                        "title": title_elem.text if title_elem is not None else "",
                        "year": year,
                        "abstract": summary_elem.text if summary_elem is not None else "",
                        "authors": authors,
                        "journal_or_conference": "arXiv",
                        "doi": None,
                        "url": url,
                    }
                    records.append(record)

                except Exception as e:
                    pass

            print(f"   → {start}-{start + this_page_size} işlendi ✓ (toplam: {len(records)})")

            start += this_page_size
            time.sleep(1)

            if len(records) >= limit:
                break

        except Exception as e:
            print(f"❌ arXiv Hatası: {e}")
            break

    print(f"🔎 arXiv toplam: {len(records)}")
    return records
