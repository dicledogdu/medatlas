"""
AŞAMA 5: Web Arayüzü - FastAPI Backend
Sağlık araştırması AI sistemi için REST API
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import json
import chromadb
from sentence_transformers import SentenceTransformer
import pandas as pd
from pydantic import BaseModel
from typing import Optional
try:
    from langchain_ollama import OllamaLLM
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    print("⚠️  langchain_ollama yüklü değil - LLM rapor oluşturma devre dışı")
from langchain_ollama import OllamaLLM
from typing import Optional

# ============================================================================
# BAŞLATMA
# ============================================================================

app = FastAPI(
    title="🏥 Sağlık Araştırması AI Sistemi",
    description="8.999 makale üzerinde semantic arama, tema analizi ve boşluk tespiti",
    version="1.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ChromaDB bağlantısı
print("📚 ChromaDB yükleniyor...")
chroma_client = chromadb.PersistentClient(path="./chromadb_data")
collection = chroma_client.get_collection(name="health_papers")
print(f"✅ ChromaDB bağlandı: {collection.count()} makale")

# Embedding modeli (lazy loading)
embedding_model = None
llm_model = None

def get_embedding_model():
    """Embedding modelini lazy loading ile getir"""
    global embedding_model
    if embedding_model is None:
        print("🔬 Embedding modeli yükleniyor...")
        try:
            embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            print("✅ Embedding modeli hazır")
        except Exception as e:
            print(f"⚠️  Embedding modeli yüklenemedi: {e}")
            print("   💡 Model daha sonra yükleme sırasında indirilecek")
    return embedding_model

def get_llm_model():
    """Ollama LLM modelini lazy loading ile getir"""
    global llm_model
    if not OLLAMA_AVAILABLE:
        return None
    if llm_model is None:
        print("🤖 LLM modeli yükleniyor (Ollama Mistral)...")
        try:
            llm_model = OllamaLLM(model="mistral", base_url="http://localhost:11434")
            # Test et
            test_response = llm_model.invoke("Hello")
            print("✅ LLM modeli hazır")
        except Exception as e:
            print(f"⚠️  LLM yüklenemedi: {e}")
            print("   💡 Ollama çalıştır: 'ollama serve' ve 'ollama pull mistral'")
            llm_model = None
    return llm_model

# Tema verilerini yükle
print("📊 Tema verileri yükleniyor...")
tema_data = None
tema_json = None
if os.path.exists("analiz/temalar.json"):
    with open("analiz/temalar.json", "r", encoding="utf-8") as f:
        tema_json = json.load(f)
    if isinstance(tema_json, dict) and "topics" in tema_json:
        tema_data = tema_json.get("topics", [])
        print(f"✅ {len(tema_data)} tema yüklendi")
    else:
        print("⚠️  Tema JSON yapısı uygunsuz")
else:
    print("⚠️  Tema dosyası bulunamadı")

# ============================================================================
# MODELLER (REQUEST/RESPONSE)
# ============================================================================

class SearchRequest(BaseModel):
    query: str
    n_results: int = 10

class ReportRequest(BaseModel):
    topic: str
    n_papers: Optional[int] = 20

class SearchResponse(BaseModel):
    query: str
    results: list
    total: int

class ReportResponse(BaseModel):
    topic: str
    report: str
    related_papers: int
    themes_found: list

class ThemesResponse(BaseModel):
    themes: dict
    total_themes: int
    total_papers: int

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Ana sayfa - HTML dashboard döndür"""
    return FileResponse("templates/index.html")

@app.get("/api/health")
async def health_check():
    """Sistem durumunu kontrol et"""
    return {
        "status": "🟢 Sistem Aktif",
        "papers": collection.count(),
        "themes": len(tema_data),
        "embedding_dim": 384
    }

@app.post("/api/search")
async def search_papers(request: SearchRequest):
    """
    Semantic arama yapı
    
    Query: Arama sorgusu (örn: "artificial intelligence healthcare")
    n_results: Kaç sonuç döneceği (default: 10)
    """
    
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Arama sorgusu boş olamaz")
    
    if request.n_results < 1 or request.n_results > 100:
        raise HTTPException(status_code=400, detail="n_results 1-100 arasında olmalı")
    
    try:
        # Embedding modelini getir
        model = get_embedding_model()
        if model is None:
            raise HTTPException(status_code=503, detail="Embedding modeli yüklenmedi")
        
        # Sorguyu vektöre çevir
        query_embedding = model.encode([request.query])[0].tolist()
        
        # ChromaDB'den ara
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=request.n_results,
            include=["documents", "distances", "metadatas"]
        )
        
        # Sonuçları formatla
        formatted_results = []
        for i, (doc, distance, metadata) in enumerate(zip(
            results['documents'][0],
            results['distances'][0],
            results['metadatas'][0]
        ), 1):
            similarity = 100 - (distance * 100)  # Benzerliği yüzdeye çevir
            formatted_results.append({
                "rank": i,
                "similarity": round(similarity, 2),
                "abstract": doc[:500] + "..." if len(doc) > 500 else doc,
                "source": metadata.get("source", "?"),
                "year": metadata.get("year", "?"),
                "authors": metadata.get("authors", "?")
            })
        
        return SearchResponse(
            query=request.query,
            results=formatted_results,
            total=len(formatted_results)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Arama hatası: {str(e)}")

@app.get("/api/themes")
async def get_themes():
    """15 tema ve istatistiklerini getir"""
    
    if not tema_data:
        raise HTTPException(status_code=404, detail="Tema verileri bulunamadı. topic_modeler.py'yi çalıştır.")
    
    # Her tema için istatistikler hazırla
    themes_with_stats = []
    total_papers = 0
    
    for theme in tema_data:
        num_papers = theme.get("documents", 0)
        total_papers += num_papers
        percentage = theme.get("percentage", 0)
        keywords = theme.get("keywords", "").split(", ") if isinstance(theme.get("keywords"), str) else []
        
        themes_with_stats.append({
            "id": theme.get("rank", len(themes_with_stats) + 1),
            "name": theme.get("name", f"Tema {len(themes_with_stats) + 1}"),
            "keywords": keywords[:10],
            "paper_count": num_papers,
            "percentage": round(percentage, 2)
        })
    
    return ThemesResponse(
        themes={"items": themes_with_stats},
        total_themes=len(themes_with_stats),
        total_papers=total_papers
    )

@app.get("/api/theme/{theme_id}")
async def get_theme_details(theme_id: int):
    """Belirli bir tema hakkında detay bilgi getir"""
    
    if not tema_data or theme_id < 1 or theme_id > len(tema_data):
        raise HTTPException(status_code=404, detail="Tema bulunamadı")
    
    theme = tema_data[theme_id - 1]
    keywords = theme.get("keywords", "").split(", ") if isinstance(theme.get("keywords"), str) else []
    
    return {
        "id": theme.get("rank", theme_id),
        "name": theme.get("name", f"Tema {theme_id}"),
        "keywords": keywords,
        "paper_count": theme.get("documents", 0),
        "percentage": theme.get("percentage", 0),
        "description": f"{theme.get('name')} alanında {theme.get('documents', 0)} makale bulunmaktadır."
    }

@app.get("/api/research-gaps")
async def get_research_gaps():
    """Araştırma boşluklarını analiz et - Yapay Zekanın Sağlık Makalelerindeki Açıkları"""
    
    if not tema_data:
        raise HTTPException(status_code=404, detail="Tema verileri bulunamadı")
    
    # Tema başına minimum makale sayısı 200 olarak düşünülüyor
    # Bu altında kalan temalar "boşluk" olarak değerlendirilir
    MIN_RESEARCH_THRESHOLD = 200
    
    gaps = []
    strong_areas = []
    
    for theme in tema_data:
        paper_count = theme.get("documents", 0)
        theme_name = theme.get("name", "Bilinmiyor")
        percentage = theme.get("percentage", 0)
        
        if paper_count < MIN_RESEARCH_THRESHOLD:
            gaps.append({
                "theme": theme_name,
                "papers": paper_count,
                "percentage": percentage,
                "urgency": "Kritik" if paper_count < 100 else "Yüksek",
                "recommendation": f"{theme_name} alanında daha fazla araştırma gereklidir"
            })
        else:
            strong_areas.append({
                "theme": theme_name,
                "papers": paper_count,
                "percentage": percentage,
                "status": "İyi Gelişmiş"
            })
    
    # Boşlukları şiddete göre sırala
    gaps.sort(key=lambda x: x["papers"])
    
    return {
        "total_gaps": len(gaps),
        "strong_areas": len(strong_areas),
        "threshold": MIN_RESEARCH_THRESHOLD,
        "critical_gaps": [g for g in gaps if g["urgency"] == "Kritik"],
        "high_gaps": [g for g in gaps if g["urgency"] == "Yüksek"],
        "all_gaps": gaps,
        "strong_research_areas": strong_areas,
        "analysis": {
            "total_papers": collection.count(),
            "coverage_percentage": round((len(strong_areas) / len(tema_data)) * 100, 1),
            "gap_percentage": round((len(gaps) / len(tema_data)) * 100, 1)
        }
    }

@app.get("/api/statistics")
async def get_statistics():
    """Genel istatistikler"""
    
    stats = {
        "total_papers": collection.count(),
        "total_themes": len(tema_data) if tema_data else 0,
        "embedding_model": "all-MiniLM-L6-v2",
        "embedding_dimension": 384,
        "database": "ChromaDB (Persistent)"
    }
    
    if tema_data:
        # Tema dağılımı
        distribution = {}
        for theme in tema_data:
            theme_name = theme.get("name", "Bilinmiyor")
            count = theme.get("documents", 0)
            distribution[theme_name] = count
        stats["theme_distribution"] = distribution
    
    return stats

@app.get("/api/timeline")
async def get_timeline_data():
    """Yıllara göre makale dağılımı (zaman serisi)"""
    
    timeline = {}
    for year in range(2010, 2026):
        timeline[str(year)] = 0
    
    try:
        # ChromaDB'den tüm verileri batch'te çek
        offset = 0
        batch_size = 1000
        
        while offset < collection.count():
            all_data = collection.get(
                offset=offset,
                limit=batch_size,
                include=["metadatas"]
            )
            
            if not all_data or not all_data['metadatas']:
                break
                
            for metadata in all_data['metadatas']:
                year = metadata.get("year")
                if year:
                    year_str = str(year)
                    if year_str in timeline:
                        timeline[year_str] += 1
            
            offset += batch_size
            
    except Exception as e:
        print(f"⚠️  Timeline verisi çekilemedi: {e}")
    
    # Sıfır olmayan yılları döndür
    timeline = {k: v for k, v in timeline.items() if v > 0}
    
    return {
        "timeline": timeline,
        "total_papers": collection.count()
    }

@app.get("/api/sources")
async def get_source_distribution():
    """Kaynak dağılımı (PubMed, arXiv, CrossRef)"""
    
    sources = {
        "PubMed": 0,
        "arXiv": 0,
        "CrossRef": 0
    }
    
    try:
        # ChromaDB'den tüm verileri batch'te çek
        offset = 0
        batch_size = 1000
        
        while offset < collection.count():
            all_data = collection.get(
                offset=offset,
                limit=batch_size,
                include=["metadatas"]
            )
            
            if not all_data or not all_data['metadatas']:
                break
                
            for metadata in all_data['metadatas']:
                source = metadata.get("source", "").lower()
                if "pubmed" in source:
                    sources["PubMed"] += 1
                elif "arxiv" in source:
                    sources["arXiv"] += 1
                elif "crossref" in source:
                    sources["CrossRef"] += 1
            
            offset += batch_size
            
    except Exception as e:
        print(f"⚠️  Kaynak verisi çekilemedi: {e}")
    
    # Yüzde hesapla
    total = sum(sources.values())
    source_data = {}
    for source, count in sources.items():
        percentage = (count / total * 100) if total > 0 else 0
        source_data[source] = {
            "count": count,
            "percentage": round(percentage, 1)
        }
    
    return source_data

@app.post("/api/generate-report")
async def generate_report(request: ReportRequest):
    """
    Belirli bir konu için LLM ile araştırma boşluğu raporu oluştur
    
    Args:
        topic: Araştırma konusu (örn: "diabetes treatment AI")
        n_papers: Kaç makale analiz edilecek (default: 20)
    
    Returns:
        LLM tarafından oluşturulan rapor + ilgili makaleler
    """
    if not request.topic.strip():
        raise HTTPException(status_code=400, detail="Konu boş olamaz")
    
    # LLM modelini kontrol et
    llm = get_llm_model()
    if llm is None:
        raise HTTPException(
            status_code=503, 
            detail="LLM modeli kullanılamıyor. Ollama çalıştırın: 'ollama serve' ve 'ollama pull mistral'"
        )
    
    try:
        # 1. İlgili makaleleri bul
        model = get_embedding_model()
        if model is None:
            raise HTTPException(status_code=503, detail="Embedding modeli yüklenmedi")
        
        query_embedding = model.encode([request.topic])[0].tolist()
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=request.n_papers,
            include=["documents", "metadatas", "distances"]
        )
        
        # 2. Makaleleri context olarak hazırla
        context_papers = []
        themes_found = set()
        for i, (doc, metadata, distance) in enumerate(zip(
            results['documents'][0][:10],  # İlk 10 makale yeterli
            results['metadatas'][0][:10],
            results['distances'][0][:10]
        ), 1):
            title = metadata.get('title', 'Başlık yok')
            year = metadata.get('year', 'N/A')
            context_papers.append(f"{i}. {title} ({year})")
            
            # Tema bilgisi varsa ekle
            if tema_data:
                for theme in tema_data:
                    if any(keyword.lower() in doc.lower() for keyword in theme.get('keywords', [])[:3]):
                        themes_found.add(theme.get('label', 'Bilinmeyen'))
        
        context = "\\n".join(context_papers)
        
        # 3. LLM prompt oluştur
        prompt = f"""Sen bir sağlık araştırması uzmanısın. Aşağıdaki konu hakkında araştırma boşluklarını ve önerileri analiz et.

KONU: {request.topic}

İLGİLİ MAKALELER (Son araştırmalardan):
{context}

VERİTABANI BİLGİSİ:
- Toplam {collection.count()} makale analiz edildi
- {len(tema_data) if tema_data else 0} ana tema tespit edildi
- Bulunan temalar: {', '.join(list(themes_found)[:5]) if themes_found else 'Henüz belirlenmedi'}

Lütfen aşağıdaki formatta bir rapor oluştur:

## 🔍 ARAŞTIRMA BOŞLUKLARI

1. **[Boşluk Başlığı]**
   - Ne eksik: ...
   - Neden önemli: ...

2. **[Boşluk Başlığı]**
   - Ne eksik: ...
   - Neden önemli: ...

## ✨ ÖNERİLEN ARAŞTIRMALAR

1. ...
2. ...
3. ...

## 📊 MEVCUT DURUM ANALİZİ

- **Araştırma Yoğunluğu:** [Yüksek/Orta/Düşük]
- **Trend:** [Artış/Azalış/Sabit]
- **Güçlü Alanlar:** ...
- **Zayıf Alanlar:** ...

Kısa, öz ve bilimsel bir dille yaz. Türkçe kullan."""

        # 4. LLM'den rapor oluştur
        print(f"🤖 LLM rapor oluşturuluyor: {request.topic}")
        report = llm.invoke(prompt)
        
        return {
            "topic": request.topic,
            "report": report,
            "related_papers": len(results['ids'][0]),
            "themes_found": list(themes_found)[:10]
        }
        
    except Exception as e:
        print(f"❌ Rapor oluşturma hatası: {e}")
        raise HTTPException(status_code=500, detail=f"Rapor oluşturulamadı: {str(e)}")

@app.get("/static/{file_path:path}")
async def static_files(file_path: str):
    """Statik dosyaları serve et"""
    file_full_path = f"static/{file_path}"
    if os.path.exists(file_full_path):
        return FileResponse(file_full_path)
    raise HTTPException(status_code=404, detail="Dosya bulunamadı")

# ============================================================================
# STARTUP
# ============================================================================

# Sunucu başladığında log yazdır
print("\n" + "="*70)
print("🚀 AŞAMA 5: WEB ARAYÜZÜ BAŞLATILIYOR")
print("="*70)
print(f"📚 Makale: {collection.count()}")
print(f"🎯 Temalar: {len(tema_data) if tema_data else 0}")
print(f"🌐 URL: http://localhost:8000")
print("="*70 + "\n")

# ============================================================================
# SUNUCU BAŞLAT
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*70)
    print("🚀 FastAPI Sunucusu Başlatılıyor...")
    print("="*70)
    print("📍 URL: http://localhost:8000")
    print("="*70 + "\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False
    )
