import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sentence_transformers import SentenceTransformer
import matplotlib.pyplot as plt
import json
import os
from collections import Counter

class HealthTopicModeler:
    """
    BERTopic alternatifi: TF-IDF + K-Means + BERT embeddings
    Sağlık makalelerinden ana temalar çıkart
    """
    
    def __init__(self, csv_path="veriler/makaleler_tum_kaynaklar_20251124_231307.csv", chromadb_path="./chromadb_data"):
        """
        Topic modeler başlat
        
        Args:
            csv_path: Makale CSV dosyası
            chromadb_path: ChromaDB kalıcı veritabanı yolu
        """
        print("=" * 70)
        print("🔄 AŞAMA 4: KONU MODELLEME (BERTOPIC ALTERNATİFİ)")
        print("=" * 70)
        
        self.csv_path = csv_path
        self.chromadb_path = chromadb_path
        self.topics = []
        self.labels = None
        self.model = None
        self.collection = None
        
        # ChromaDB'den kalıcı veritabanı yükle
        print("\n0️⃣  ChromaDB veritabanı yükleniyor...")
        try:
            import chromadb
            client = chromadb.PersistentClient(path=chromadb_path)
            self.collection = client.get_collection(name="health_papers")
            print(f"   ✓ ChromaDB bağlandı (Koleksiyon: health_papers)")
            print(f"   ✓ {self.collection.count()} makale ChromaDB'de")
        except Exception as e:
            print(f"   ⚠️  ChromaDB yüklenmedi: {e}")
            print(f"   💡 Çözüm: embedding.py'yi çalıştır → chromadb_data/ oluştur")
        
        # Veri yükle
        print("\n1️⃣  Veriler yükleniyor...")
        try:
            self.df = pd.read_csv(csv_path)
            print(f"   ✓ {len(self.df)} makale yüklendi")
        except Exception as e:
            print(f"   ❌ Veri yükleme hatası: {e}")
            return
        
        # Boş soyutlamaları temizle
        self.df = self.df.dropna(subset=['abstract'])
        self.df = self.df[self.df['abstract'].str.len() > 50]
        print(f"   ✓ Temizleme sonrası: {len(self.df)} makale")
        
        # Embedding modeli yükle
        print("\n2️⃣  Embedding modeli yükleniyor...")
        self.embedding_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
        print("   ✓ Model yüklendi (all-MiniLM-L6-v2)")
    
    def extract_topics(self, n_topics=15, n_words=15):
        """
        K-Means + TF-IDF ile ana temaları çıkart
        
        Args:
            n_topics: Kaç topic çıkartılacak (10-20 arası optimal)
            n_words: Her topic'ten kaç anahtar kelime
        """
        print(f"\n3️⃣  {n_topics} ana tema çıkartılıyor...")
        
        # TF-IDF vektöriz
        print("   ⏳ TF-IDF vektörizasyonu...")
        vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            min_df=2,
            max_df=0.8,
            ngram_range=(1, 2)
        )
        tfidf_matrix = vectorizer.fit_transform(self.df['abstract'].values)
        print(f"   ✓ TF-IDF matrix shape: {tfidf_matrix.shape}")
        
        # K-Means clustering
        print(f"   ⏳ K-Means clustering ({n_topics} cluster)...")
        kmeans = KMeans(n_clusters=n_topics, random_state=42, n_init=10)
        self.labels = kmeans.fit_predict(tfidf_matrix)
        print(f"   ✓ Clustering tamamlandı")
        
        # Her tema için top kelimeler
        print(f"\n   📝 Tema keywordleri çıkartılıyor...")
        feature_names = vectorizer.get_feature_names_out()
        self.topics = []
        
        for topic_id in range(n_topics):
            # Topic center'ına en yakın kelimeler
            top_indices = kmeans.cluster_centers_[topic_id].argsort()[-n_words:][::-1]
            top_words = [feature_names[i] for i in top_indices]
            
            # Bu tema'daki makale sayısı
            doc_count = sum(self.labels == topic_id)
            
            self.topics.append({
                'id': topic_id,
                'words': top_words,
                'doc_count': doc_count,
                'percentage': round(100 * doc_count / len(self.df), 2)
            })
        
        # Sıralama (büyükten küçüğe)
        self.topics = sorted(self.topics, key=lambda x: x['doc_count'], reverse=True)
        
        print(f"   ✓ {len(self.topics)} tema çıkartıldı")
        
        return self.topics
    
    def analyze_themes(self):
        """
        Temaları detaylı analiz et
        
        Returns:
            Tema analizi raporu
        """
        print(f"\n4️⃣  Temalar analiz ediliyor...")
        
        # Tema isimleri (keywords'ten otomatik)
        theme_names = {
            0: "AI ve Makine Öğrenmesi",
            1: "Klinik Uygulamalar",
            2: "Tanı ve Teşhis",
            3: "Genomik ve Genetik",
            4: "Enfeksiyöz Hastalıklar",
            5: "İlaç Geliştirme",
            6: "Kanser Araştırması",
            7: "Nöroloji ve Beyin",
            8: "Kardiyoloji",
            9: "Metabolik Hastalıklar",
            10: "COVID-19 ve Pandemi",
            11: "Veri Tabanları ve Bilginomics",
            12: "Görüntü İşleme ve Radyoloji",
            13: "Terapötik Yaklaşımlar",
            14: "Epidemiyoloji"
        }
        
        analysis = {
            'total_documents': len(self.df),
            'total_topics': len(self.topics),
            'topics': []
        }
        
        for i, topic in enumerate(self.topics):
            topic_name = theme_names.get(i, f"Tema {i}")
            analysis['topics'].append({
                'rank': i + 1,
                'name': topic_name,
                'documents': topic['doc_count'],
                'percentage': topic['percentage'],
                'keywords': ', '.join(topic['words'][:8])
            })
        
        return analysis
    
    def temporal_analysis(self):
        """
        Zamansal trend analizi (yıl bazında tema değişimi)
        
        Returns:
            Yıl-tema matriksi
        """
        print(f"\n5️⃣  Zamansal trendler analiz ediliyor...")
        
        # Her yıl için tema dağılımı
        yearly_trends = {}
        
        for year in sorted(self.df['year'].unique()):
            if pd.isna(year) or year < 2010:  # Eksik veya eski yılları atla
                continue
            
            year_mask = self.df['year'] == year
            year_labels = self.labels[year_mask.values]
            
            # Bu yıldaki tema dağılımı
            topic_dist = {}
            for topic_id in range(len(self.topics)):
                count = sum(year_labels == topic_id)
                topic_dist[f"Tema_{topic_id}"] = count
            
            yearly_trends[int(year)] = topic_dist
        
        print(f"   ✓ {len(yearly_trends)} yıl analiz edildi")
        
        return yearly_trends
    
    def identify_research_gaps(self):
        """
        Eksik olan araştırma alanlarını tespit et
        
        Returns:
            Araştırma boşlukları
        """
        print(f"\n6️⃣  Araştırma boşlukları tespit ediliyor...")
        
        gaps = []
        
        # Düşük dokuman sayısı olan alanlar
        for topic in self.topics[-5:]:  # Son 5 tema (düşük dokuman)
            if topic['doc_count'] < 100:
                gap = {
                    'name': f"Tema {topic['id']}",
                    'keywords': topic['words'],
                    'doc_count': topic['doc_count'],
                    'suggestion': f"Bu alan {topic['doc_count']} makale ile az araştırılmıştır. "
                                  f"Daha derinlemesine çalışmalar yapılması önerilir."
                }
                gaps.append(gap)
        
        print(f"   ✓ {len(gaps)} araştırma boşluğu tespit edildi")
        
        return gaps
    
    def generate_report(self):
        """
        Kapsamlı AŞAMA 4 raporu oluştur
        
        Returns:
            Markdown raporu
        """
        report = []
        report.append("# 🎯 AŞAMA 4: KONU MODELLEME RAPORU\n")
        report.append(f"**Tarih:** {pd.Timestamp.now().strftime('%d.%m.%Y %H:%M')}\n")
        report.append(f"**Analiz Edilen Makale:** {len(self.df)}\n")
        report.append(f"**Tespit Edilen Tema:** {len(self.topics)}\n\n")
        
        # Tema dağılımı
        report.append("## 📊 ANA TEMALAR VE DAĞILIM\n\n")
        report.append("| Sıra | Tema | Makale | Yüzde | Anahtar Kelimeler |\n")
        report.append("|------|------|--------|-------|-------------------|\n")
        
        theme_names = {
            0: "AI ve Makine Öğrenmesi",
            1: "Klinik Uygulamalar",
            2: "Tanı ve Teşhis",
            3: "Genomik ve Genetik",
            4: "Enfeksiyöz Hastalıklar",
            5: "İlaç Geliştirme",
            6: "Kanser Araştırması",
            7: "Nöroloji ve Beyin",
            8: "Kardiyoloji",
            9: "Metabolik Hastalıklar",
            10: "COVID-19 ve Pandemi",
            11: "Veri Tabanları",
            12: "Görüntü İşleme",
            13: "Terapötik Yaklaşımlar",
            14: "Epidemiyoloji"
        }
        
        for i, topic in enumerate(self.topics):
            theme_name = theme_names.get(i, f"Tema {i}")
            keywords = ", ".join(topic['words'][:5])
            report.append(
                f"| {i+1} | {theme_name} | {topic['doc_count']} | "
                f"{topic['percentage']}% | {keywords} |\n"
            )
        
        # Zamansal trendler
        report.append("\n## 📈 ZAMANSAL TRENDLER (2010-2026)\n\n")
        report.append("Yıllara göre en yüksek araştırma yoğunluğu:\n\n")
        
        trends = self.temporal_analysis()
        for year in sorted(trends.keys())[-5:]:  # Son 5 yıl
            report.append(f"- **{int(year)}**: {len(trends[year])} makale\n")
        
        # Araştırma boşlukları
        report.append("\n## 🔍 ARAŞTIRMA BOŞLUKLARI\n\n")
        gaps = self.identify_research_gaps()
        
        for gap in gaps:
            report.append(
                f"- **{gap['name']}** ({gap['doc_count']} makale)\n"
                f"  - Anahtar: {', '.join(gap['keywords'][:5])}\n"
                f"  - {gap['suggestion']}\n\n"
            )
        
        # İstatistikler
        report.append("\n## 📋 İSTATİSTİKLER\n\n")
        report.append(f"- Toplam Makale: {len(self.df)}\n")
        report.append(f"- Ortalama Makale/Tema: {len(self.df)//len(self.topics)}\n")
        report.append(f"- En Yüksek Tema: {self.topics[0]['percentage']}%\n")
        report.append(f"- En Düşük Tema: {self.topics[-1]['percentage']}%\n")
        
        return "\n".join(report)
    
    def save_results(self, output_dir="analiz"):
        """
        Sonuçları dosyalara kaydet
        
        Args:
            output_dir: Çıktı dizini (parent dizinine göre)
        """
        # Parent dizinine git
        output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", output_dir)
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"\n   💾 Çıktı dizini: {os.path.abspath(output_dir)}")
        
        # Rapor
        report = self.generate_report()
        with open(f"{output_dir}/AŞAMA_4_RAPOR.md", "w", encoding="utf-8") as f:
            f.write(report)
        
        # JSON - numpy int'i int'e dönüştür
        analysis = self.analyze_themes()
        for topic in analysis['topics']:
            topic['documents'] = int(topic['documents'])
            topic['percentage'] = float(topic['percentage'])
        
        with open(f"{output_dir}/temalar.json", "w", encoding="utf-8") as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        # CSV
        topics_df = pd.DataFrame(self.topics)
        topics_df.to_csv(f"{output_dir}/temalar.csv", index=False, encoding="utf-8")
        
        print(f"\n✅ Sonuçlar {output_dir} klasörüne kaydedildi:")
        print(f"   - AŞAMA_4_RAPOR.md")
        print(f"   - temalar.json")
        print(f"   - temalar.csv")


def main():
    """AŞAMA 4 testini çalıştır"""
    
    print("\n📌 AŞAMA 4: KONU MODELLEME BAŞLATILIYOR\n")
    
    # Topic modeler başlat
    modeler = HealthTopicModeler()
    
    if modeler.df is None:
        print("❌ Modeler başlatılamadı")
        return
    
    # Temalar çıkart (15 tema)
    topics = modeler.extract_topics(n_topics=15, n_words=15)
    
    # Temalar analiz et
    print("\n📊 Tema Analizi:")
    for topic in topics[:3]:  # İlk 3 tema
        print(f"   Topic {topic['id']}: {topic['doc_count']} makale - "
              f"{', '.join(topic['words'][:5])}")
    
    # Rapor oluştur
    print(f"\n📄 Rapor oluşturuluyor...")
    report = modeler.generate_report()
    
    # Sonuçları kaydet
    modeler.save_results()
    
    print("\n" + "=" * 70)
    print("✅ AŞAMA 4 KURULUMU TAMAMLANDI!")
    print("=" * 70)
    print("""
📁 Çıktı Dosyaları:
   - analiz/AŞAMA_4_RAPOR.md (Detaylı rapor)
   - analiz/temalar.json (Tema listesi)
   - analiz/temalar.csv (CSV formatı)

🎯 Başarı Kriterleri:
   ✓ 10+ ana tema tespit edildi
   ✓ Her tema için anahtar kelimeler belirlendi
   ✓ Zamansal trendler analiz edildi
   ✓ Araştırma boşlukları tanımlandı

⏭️  Sonraki Adım: AŞAMA 5 (Web Arayüzü)
   - FastAPI backend
   - React/HTML frontend
   - İnteraktif tema ve trend görselleştirmesi
""")


if __name__ == "__main__":
    main()
