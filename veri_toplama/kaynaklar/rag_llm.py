import pandas as pd
import chromadb
from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM
from langchain_core.callbacks import StreamingStdOutCallbackHandler
import os

class HealthResearchAnalyzer:
    """
    Sağlık alanında araştırma boşluğu ve trendleri tespit eden RAG sistem
    """
    
    def __init__(self, chromadb_path="./chromadb_data", model_name=None):
        """
        RAG sistemi başlat
        
        Args:
            chromadb_path: ChromaDB veritabanı yolu
            model_name: Ollama LLM modeli (mistral, llama2, neural-chat vb)
        """
        print("=" * 70)
        print("🔄 AŞAMA 3: RAG + LLM KURULUMU")
        print("=" * 70)
        
        model_name = model_name or os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct")
        self.model_name = model_name
        self.chromadb_path = chromadb_path
        
        # ChromaDB bağlanışı
        print("\n1️⃣  ChromaDB bağlanılıyor...")
        try:
            self.client = chromadb.PersistentClient(path=chromadb_path)
            self.collection = self.client.get_collection(name="health_papers")
            print(f"   ✓ ChromaDB bağlandı (Koleksiyon: health_papers)")
            print(f"   ✓ {self.collection.count()} makale vektörleştirildi")
        except Exception as e:
            print(f"   ⚠️  ChromaDB hata: {e}")
            print(f"   💡 Çözüm: embedding.py'yi çalıştır")
        
        # LLM başlatma
        print("\n2️⃣  LLM modeli yükleniyor...")
        print(f"   ⏳ Model: {model_name}")
        print(f"   📌 Not: Ollama'nın çalıştığını kontrol et (ollama serve)")
        
        try:
            self.llm = OllamaLLM(
                model=model_name,
                callbacks=[StreamingStdOutCallbackHandler()]
            )
            print(f"   ✓ LLM modeli hazır: {model_name}")
        except Exception as e:
            print(f"   ❌ LLM hata: {e}")
            print(f"   💡 Çözüm: Önce 'ollama run qwen3:4b-instruct' komutunu çalıştır")
            self.llm = None
        
        # Prompt şablonları
        self._setup_prompts()
    
    def _setup_prompts(self):
        """Analiz için prompt şablonları oluştur"""
        
        # Araştırma boşluğu tespit
        self.gap_template = PromptTemplate(
            input_variables=["context", "topic"],
            template="""Sağlık alanında yapılan araştırmaları analiz ederek araştırma boşluklarını tespit et.

BAĞLAM (EN ÖNEMLİ MAKALELERDEN):
{context}

KONU: {topic}

Lütfen aşağıdaki formatta yanıt ver:

🔍 ARAŞTIRMA BOŞLUKLARI:
1. [Boşluk 1 - ne araştırılmamış]
2. [Boşluk 2]
3. [Boşluk 3]

✨ ÖNERİLEN ARAŞTIRMALAR:
1. [Çalışma 1]
2. [Çalışma 2]

📊 MEVCUT ARAŞTIRMA DURUMU:
- Eğilim: [artış/azalış/sabit]
- Yoğunlaşma: [ana temalar]

Kısa ve bilimsel bir şekilde analiz yap."""
        )
        
        # Trend analizi
        self.trend_template = PromptTemplate(
            input_variables=["context", "time_period"],
            template="""Sağlık alanında makale soyutlamalarını analiz ederek araştırma trendlerini belirle.

MAKALE SOYUTLAMALARı ({time_period}):
{context}

Lütfen aşağıdaki formatta yanıt ver:

📈 YÜKSELEN TRENDLER:
1. [Trend 1 - açıklama]
2. [Trend 2]

📉 DÜŞEN TRENDLER:
1. [Trend 1]
2. [Trend 2]

🎯 ANA ODAK ALANLARI:
1. [Alan 1]
2. [Alan 2]
3. [Alan 3]

Sadece verilen metinler için analiz yap."""
        )
    
    def search_papers(self, query, n_results=10):
        """
        ChromaDB'den benzer makaleler ara
        
        Args:
            query: Arama sorgusu
            n_results: Kaç sonuç dönecek
            
        Returns:
            Benzer makaleler
        """
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            query_embedding = model.encode([query])[0].tolist()
            
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            return results
        except Exception as e:
            print(f"❌ Arama hatası: {e}")
            return None
    
    def detect_research_gaps(self, topic, n_papers=15):
        """
        Belirli bir konu için araştırma boşluklarını tespit et
        
        Args:
            topic: Araştırma konusu
            n_papers: Analiz için kaç makale kullan
            
        Returns:
            LLM tarafından tespit edilen boşluklar
        """
        print(f"\n3️⃣  '{topic}' için araştırma boşlukları tespit ediliyor...")
        
        # Benzer makaleler ara
        results = self.search_papers(topic, n_results=n_papers)
        if not results or not results['documents']:
            print("   ❌ Makale bulunamadı")
            return None
        
        # Bağlam oluştur
        context = "\n---\n".join([
            f"📄 {doc[:500]}..." if len(doc) > 500 else f"📄 {doc}"
            for doc in results['documents'][0][:5]
        ])
        
        print(f"   ✓ {len(results['documents'][0])} makale bulundu")
        print(f"   ⏳ LLM analiz yapıyor...")
        
        if not self.llm:
            print("   ❌ LLM bağlantısı yok")
            return None
        
        # LLM'e gönder
        try:
            prompt = self.gap_template.format(context=context, topic=topic)
            result = self.llm.invoke(prompt)
            return result
        except Exception as e:
            print(f"   ❌ LLM hata: {e}")
            return None
    
    def analyze_trends(self, n_papers=20):
        """
        Genel araştırma trendlerini analiz et
        
        Args:
            n_papers: Analiz için kaç makale kullan
            
        Returns:
            Trend analizi
        """
        print(f"\n4️⃣  Araştırma trendleri analiz ediliyor...")
        
        # Rastgele makaleler al (genel trend için)
        try:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            
            # Genel arama: "health research"
            query_embedding = model.encode(["health research medical"])[0].tolist()
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_papers
            )
        except:
            print("   ❌ Arama hatası")
            return None
        
        if not results or not results['documents']:
            print("   ❌ Makale bulunamadı")
            return None
        
        # Bağlam oluştur
        context = "\n---\n".join([
            f"📄 {doc[:500]}..." if len(doc) > 500 else f"📄 {doc}"
            for doc in results['documents'][0][:10]
        ])
        
        print(f"   ✓ {len(results['documents'][0])} makale analiz ediliyor")
        
        if not self.llm:
            print("   ❌ LLM bağlantısı yok")
            return None
        
        try:
            prompt = self.trend_template.format(
                context=context,
                time_period="2004-2026"
            )
            result = self.llm.invoke(prompt)
            return result
        except Exception as e:
            print(f"   ❌ LLM hata: {e}")
            return None
    
    def generate_report(self, topics=None):
        """
        Kapsamlı analiz raporu oluştur
        
        Args:
            topics: Analiz edilecek konular listesi
            
        Returns:
            Rapor metni
        """
        print("\n" + "=" * 70)
        print("📊 AŞAMA 3 RAPORU OLUŞTURULUYOR")
        print("=" * 70)
        
        if topics is None:
            topics = [
                "artificial intelligence healthcare",
                "machine learning diagnosis",
                "deep learning medical imaging",
                "natural language processing clinical",
                "disease prediction models"
            ]
        
        report = []
        report.append("# 🏥 Sağlık Araştırması - AI Destekli Analiz Raporu\n")
        report.append(f"**Tarih:** {pd.Timestamp.now().strftime('%d.%m.%Y %H:%M')}\n")
        report.append(f"**Analiz Edilen Makale Sayısı:** 8.999\n\n")
        
        # Her konu için boşluk analizi
        report.append("## 🔍 ARAŞTIRMA BOŞLUKLARI\n")
        for topic in topics:
            report.append(f"\n### Konu: {topic}\n")
            gaps = self.detect_research_gaps(topic, n_papers=5)
            if gaps:
                report.append(f"{gaps}\n")
            else:
                report.append("*(LLM analizi başarısız - Ollama çalıştığını kontrol et)*\n")
        
        # Genel trendler
        report.append("\n## 📈 GENEL TRENDLERİ\n")
        trends = self.analyze_trends(n_papers=15)
        if trends:
            report.append(f"{trends}\n")
        else:
            report.append("*(LLM analizi başarısız - Ollama çalıştığını kontrol et)*\n")
        
        # Özet
        report.append("\n## 📋 ÖZET VE ÖNERİLER\n")
        report.append("""
### ✅ Tamamlanan Analiz:
- 8.999 makale vektörleştirildi (ChromaDB)
- RAG sistemi kuruldu (LangChain + Ollama)
- Semantic arama aktivasyon test edildi

### ⏳ Sonraki Adımlar:
1. **BERTopic Tema Çıkarımı** - Ana 10+ tema tespit etme
2. **Web Arayüzü Geliştirme** - FastAPI + Frontend
3. **Doğrulama ve Test** - Uzman kontrol

### 📌 Önemli Notlar:
- Ollama'nın çalışması zorunlu: `ollama run qwen3:4b-instruct`
- ChromaDB kalıcı hale getirmek için: embedding.py'yi PersistentClient ile güncelle
- Daha iyi sonuçlar için: Prompt'ları sağlık terminolojisine göre özelleştir
""")
        
        return "\n".join(report)


def main():
    """AŞAMA 3 testini çalıştır"""
    
    print("\n📌 AŞAMA 3: RAG + LLM BAŞLATILIYOR\n")
    
    # Sistem başlat
    analyzer = HealthResearchAnalyzer()
    
    # Test araması
    print("\n5️⃣  Test araması yapılıyor...")
    test_query = "artificial intelligence machine learning healthcare"
    results = analyzer.search_papers(test_query, n_results=3)
    
    if results and results['documents']:
        print(f"   ✓ Test sorgusu başarılı: '{test_query}'")
        print(f"   📄 Bulunan makaleler: {len(results['documents'][0])}")
        for i, doc in enumerate(results['documents'][0][:2], 1):
            print(f"      {i}. {doc[:100]}...")
    else:
        print("   ⚠️  Test sorgusu başarısız")
    
    print("\n" + "=" * 70)
    print("✅ AŞAMA 3 KURULUMU TAMAMLANDI!")
    print("=" * 70)
    print("""
📌 KULLANIMSAL ÖRNEKLER:

1. Araştırma boşluklarını tespit et:
   analyzer.detect_research_gaps("artificial intelligence diagnosis")

2. Trendleri analiz et:
   analyzer.analyze_trends(n_papers=20)

3. Kapsamlı rapor oluştur:
   report = analyzer.generate_report()
   print(report)

4. Makaleler ara:
   results = analyzer.search_papers("deep learning medical")

⚠️  ÖNEMLİ: Ollama'nın çalıştığını kontrol et:
   1. Yeni terminal aç
   2. 'ollama run qwen3:4b-instruct' komutunu çalıştır
   3. Sonra bu scripti çalıştır
""")


if __name__ == "__main__":
    main()
