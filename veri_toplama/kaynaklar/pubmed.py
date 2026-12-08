# veri_toplama/kaynaklar/pubmed.py

from Bio import Entrez
import time
import os
from dotenv import load_dotenv

load_dotenv()

Entrez.email = os.environ.get("NCBI_EMAIL", "")
Entrez.api_key = os.environ.get("NCBI_API_KEY")
Entrez.timeout = 30     # Timeout 30 saniye


def fetch_pubmed_details(id_list, retries=3):
    """PubMed ID listesinden abstract + year + authors + journal bilgilerini çeker."""
    if not id_list:
        return []

    ids = ",".join(id_list)

    for attempt in range(retries):
        try:
            handle = Entrez.efetch(
                db="pubmed",
                id=ids,
                rettype="abstract",
                retmode="xml"
            )
            data = Entrez.read(handle)
            return _parse_pubmed_data(data)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            if attempt < retries - 1:
                print(f"   ⚠️  Deneme {attempt + 1} başarısız, yeniden deniyor...")
                time.sleep(3)
            else:
                print(f"   ❌ Detay çekme başarısız")
                return []

    return []


def _parse_pubmed_data(data):
    """PubMed XML verisini parse eder."""
    records = []
    
    for article in data.get("PubmedArticle", []):
        try:
            medline = article["MedlineCitation"]
            info = medline["Article"]

            # Başlık
            title = str(info.get("ArticleTitle", ""))

            # Özet
            abstract = ""
            if "Abstract" in info:
                abstract_all = info["Abstract"]["AbstractText"]
                abstract = " ".join(str(a) for a in abstract_all)

            # Yıl
            pub_date = info["Journal"]["JournalIssue"].get("PubDate", {})
            year = pub_date.get("Year", None)

            # Yazarlar
            authors = []
            if "AuthorList" in info:
                for a in info["AuthorList"]:
                    if "LastName" in a and "Initials" in a:
                        authors.append(f"{a['LastName']} {a['Initials']}")
            authors = "; ".join(authors)

            # Journal
            journal = info["Journal"]["Title"]

            records.append({
                "source": "pubmed",
                "title": title,
                "abstract": abstract,
                "year": year,
                "authors": authors,
                "journal_or_conference": journal,
                "source_id": medline.get("PMID", "")
            })

        except Exception:
            pass  # Tek kayıt hatası, devam et

    return records


def fetch_from_pubmed(query, retmax=200, max_records=5000):
    """
    PubMed'i sayfalı (paginated) olarak tarar.
    """
    print(f"\n📚 PubMed: '{query}' araması yapılıyor...")

    all_records = []
    retstart = 0
    retry_count = 0
    max_retries = 2

    while retstart < max_records:
        try:
            search = Entrez.esearch(
                db="pubmed",
                term=query,
                retstart=retstart,
                retmax=retmax
            )
            result = Entrez.read(search)
            id_list = result["IdList"]
            retry_count = 0  # Başarılı olunca sayaç sıfırla

        except KeyboardInterrupt:
            print("   ⏸️  Kullanıcı durdu")
            break
        except Exception as e:
            print(f"   ❌ PubMed ID çekme hatası: {str(e)[:30]}")
            retry_count += 1
            
            if retry_count < max_retries:
                print(f"   🔄 {retry_count}/{max_retries} - Yeniden deniyor...")
                time.sleep(5)
                continue
            else:
                print(f"   ❌ Başarısız, devam edilemez")
                break

        if not id_list:
            print("🔚 ID kalmadı.")
            break

        print(f"🔎 {retstart}-{retstart + retmax} arasında {len(id_list)} ID bulundu...")

        # Her sayfanın detaylarını çek
        page_records = fetch_pubmed_details(id_list)
        all_records.extend(page_records)

        if page_records:
            print(f"   → {len(page_records)} kayıt işlendi ✓ (toplam: {len(all_records)})")
        else:
            print(f"   → Kayıt işlenmedi (toplam: {len(all_records)})")

        # Bitirme kontrolü
        retstart += retmax
        if len(all_records) >= max_records:
            break

        time.sleep(0.5)  # NCBI rate limit

    print(f"📦 PubMed toplam kayıt: {len(all_records)}\n")
    return all_records
