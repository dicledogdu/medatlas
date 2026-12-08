"""
MODÜLER YAPISI KATMANI: Soyut Veri Kaynağı Sınıfı
Yeni veri kaynakları kolayca eklenebilmesi için base class

Tasarım Deseni: Abstract Factory + Strategy
- Her yeni kaynak bu base class'tan inherit eder
- Veri formatı standartlaştırılır
- Plugin mimarisi için hazır
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging


# ============================================================================
# VERİ MODELLERI (Standardize Format)
# ============================================================================

@dataclass
class ResearchPaper:
    """Standart makale format - tüm kaynaklar bu şemayı takip eder"""
    
    title: str
    abstract: str
    authors: str
    year: int
    source: str  # "PubMed", "arXiv", "CrossRef"
    url: Optional[str] = None
    doi: Optional[str] = None
    keywords: List[str] = None
    citation_count: int = 0
    journal: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Sözlüğe dönüştür"""
        return {
            "title": self.title,
            "abstract": self.abstract,
            "authors": self.authors,
            "year": self.year,
            "source": self.source,
            "url": self.url,
            "doi": self.doi,
            "keywords": self.keywords or [],
            "citation_count": self.citation_count,
            "journal": self.journal
        }


@dataclass
class DataSourceMetrics:
    """Veri kaynağı istatistikleri"""
    source_name: str
    total_fetched: int
    successful: int
    failed: int
    errors: List[str]
    execution_time_seconds: float
    
    @property
    def success_rate(self) -> float:
        """Başarı oranı (%)"""
        if self.total_fetched == 0:
            return 0.0
        return (self.successful / self.total_fetched) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source_name,
            "total": self.total_fetched,
            "successful": self.successful,
            "failed": self.failed,
            "success_rate": round(self.success_rate, 2),
            "errors": self.errors[:5]  # İlk 5 hatayı göster
        }


# ============================================================================
# ABSTRACT BASE CLASS
# ============================================================================

class AbstractDataSource(ABC):
    """
    Tüm veri kaynakları için temel sınıf
    
    Kullanım Örneği:
    ```
    class NewSourceAPI(AbstractDataSource):
        def __init__(self, api_key: str):
            super().__init__("NewSource")
            self.api_key = api_key
        
        def fetch_papers(self, query: str, limit: int = 100) -> List[ResearchPaper]:
            # API'ye çağrı yap
            # Sonuçları ResearchPaper'a dönüştür
            papers = []
            # ...
            return papers
    ```
    """
    
    def __init__(self, source_name: str):
        self.source_name = source_name
        self.logger = logging.getLogger(f"DataSource.{source_name}")
        self.metrics = DataSourceMetrics(
            source_name=source_name,
            total_fetched=0,
            successful=0,
            failed=0,
            errors=[],
            execution_time_seconds=0.0
        )
    
    @abstractmethod
    def fetch_papers(self, query: str, limit: int = 100) -> List[ResearchPaper]:
        """
        Makaleleri getir
        
        Args:
            query: Arama sorgusu
            limit: Maksimum makale sayısı
        
        Returns:
            List[ResearchPaper]: Bulunan makaleler
        """
        pass
    
    @abstractmethod
    def validate_connection(self) -> Tuple[bool, str]:
        """
        Bağlantı kontrolü
        
        Returns:
            (başarılı, mesaj)
        """
        pass
    
    def get_metrics(self) -> Dict[str, Any]:
        """İstatistikleri getir"""
        return self.metrics.to_dict()
    
    def _normalize_paper(self, data: Dict[str, Any]) -> Optional[ResearchPaper]:
        """
        Ham veriyi ResearchPaper'a dönüştür
        Alt sınıflar tarafından override edilebilir
        """
        try:
            paper = ResearchPaper(
                title=data.get("title", ""),
                abstract=data.get("abstract", ""),
                authors=data.get("authors", ""),
                year=int(data.get("year", 0)),
                source=self.source_name,
                url=data.get("url"),
                doi=data.get("doi"),
                keywords=data.get("keywords", []),
                citation_count=int(data.get("citation_count", 0)),
                journal=data.get("journal")
            )
            return paper
        except Exception as e:
            self.logger.error(f"Paper normalization hatası: {e}")
            self.metrics.failed += 1
            self.metrics.errors.append(str(e))
            return None
    
    def _update_metrics(self, success: bool) -> None:
        """Metrikleri güncelle"""
        self.metrics.total_fetched += 1
        if success:
            self.metrics.successful += 1
        else:
            self.metrics.failed += 1


# ============================================================================
# HAZIR KAYNAK IMPLEMENTASYONLARI (Modüler Sistem)
# ============================================================================

class DataSourceRegistry:
    """
    Veri kaynakları kayıt sistemi
    Eklenti (plugin) mimarisi için
    """
    
    _sources: Dict[str, type] = {}
    
    @classmethod
    def register(cls, source_name: str, source_class: type) -> None:
        """Yeni kaynak kaydı yap"""
        if not issubclass(source_class, AbstractDataSource):
            raise TypeError(f"{source_class} AbstractDataSource'dan inherit etmeli")
        cls._sources[source_name] = source_class
        logging.getLogger("DataSourceRegistry").info(f"✅ {source_name} kaydedildi")
    
    @classmethod
    def create(cls, source_name: str, **kwargs) -> Optional[AbstractDataSource]:
        """Kaynak örneği oluştur"""
        if source_name not in cls._sources:
            raise ValueError(f"Bilinmeyen kaynak: {source_name}")
        return cls._sources[source_name](**kwargs)
    
    @classmethod
    def list_sources(cls) -> List[str]:
        """Tüm kayıtlı kaynakları listele"""
        return list(cls._sources.keys())
    
    @classmethod
    def get_source_class(cls, source_name: str) -> Optional[type]:
        """Kaynak sınıfını getir"""
        return cls._sources.get(source_name)


# ============================================================================
# DECORATOR: ÇOKLU KAYA KAYNAĞI BAĞDAŞTIRICISI
# ============================================================================

class MultiSourceAggregator:
    """
    Birden fazla kaynaktan veri topla
    Sonuçları birleştir ve duplicates'i kaldır
    """
    
    def __init__(self, sources: List[AbstractDataSource]):
        self.sources = sources
        self.logger = logging.getLogger("MultiSourceAggregator")
    
    def fetch_papers(self, query: str, limit: int = 100) -> Tuple[List[ResearchPaper], Dict[str, Any]]:
        """
        Tüm kaynaklardan veri topla
        
        Returns:
            (makaleler, istatistikler)
        """
        all_papers = []
        metrics = {}
        
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if not self.sources or limit == 0:
            return [], {}
        papers_per_source, remainder = divmod(limit, len(self.sources))
        
        for index, source in enumerate(self.sources):
            quota = papers_per_source + (1 if index < remainder else 0)
            if quota == 0:
                continue
            try:
                self.logger.info(f"⏳ {source.source_name}'den veriler çekiliyor...")
                papers = source.fetch_papers(query, limit=quota)
                all_papers.extend(papers)
                metrics[source.source_name] = source.get_metrics()
                self.logger.info(f"✅ {source.source_name}: {len(papers)} makale")
            except Exception as e:
                self.logger.error(f"❌ {source.source_name} hatası: {e}")
                metrics[source.source_name] = {"error": str(e)}
        
        # Duplicates'i kaldır (title ve DOI'ye göre)
        unique_papers = self._remove_duplicates(all_papers)
        
        return unique_papers[:limit], metrics
    
    def _remove_duplicates(self, papers: List[ResearchPaper]) -> List[ResearchPaper]:
        """Taklitçi makaleleri kaldır"""
        seen = set()
        unique = []
        
        for paper in papers:
            # DOI varsa onu kullan, yoksa title kullan
            title = " ".join(paper.title.casefold().split())
            doi = (paper.doi or "").lower().strip().removeprefix("https://doi.org/")
            keys = {"title:" + title}
            if doi:
                keys.add("doi:" + doi)
            duplicate = bool(keys & seen)
            seen.update(keys)
            if not duplicate:
                unique.append(paper)
        
        return unique


# ============================================================================
# ÖRNEK UYGULAMA (Test amaçlı)
# ============================================================================

if __name__ == "__main__":
    print("🔬 Soyut Veri Kaynağı Sistemi Test Ediliyor\n")
    
    # Örnek Paper oluştur
    sample_paper = ResearchPaper(
        title="Test Makalesi",
        abstract="Bu test makalesidir",
        authors="John Doe",
        year=2025,
        source="TestSource",
        doi="10.1234/test",
        keywords=["test", "example"]
    )
    
    print("📄 Örnek Makale:")
    print(f"   Başlık: {sample_paper.title}")
    print(f"   Yıl: {sample_paper.year}")
    print(f"   DOI: {sample_paper.doi}")
    print(f"   Sözlük Format: {sample_paper.to_dict()}")
    
    # Metrikleri test et
    print("\n📊 Metrikleri Test Et:")
    metrics = DataSourceMetrics(
        source_name="TestSource",
        total_fetched=100,
        successful=95,
        failed=5,
        errors=["Error 1", "Error 2"],
        execution_time_seconds=5.23
    )
    print(f"   Başarı Oranı: {metrics.success_rate}%")
    print(f"   Çalıştırma Süresi: {metrics.execution_time_seconds}s")
    print(f"   Metrikleri Sözlük: {metrics.to_dict()}")
    
    print("\n✅ Soyut sistem test edildi!")
