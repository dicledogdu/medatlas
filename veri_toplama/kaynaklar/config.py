"""
MODÜLERLİK KATMANI: Farklı alanlar için ayar yöneticisi
Sistem, sağlık alanının dışında başka alanlara da uyarlanabilir

Özellikleri:
- Alan (domain) spesifik konfigürasyonlar
- Kaynak ve model seçimi
- Tematik kategori tanımları
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import os


class DomainType(Enum):
    """Desteklenen araştırma alanları"""
    HEALTH = "health"
    AI = "ai"
    ECONOMICS = "economics"
    ENVIRONMENTAL = "environmental"
    PHYSICS = "physics"


@dataclass
class EmbeddingConfig:
    """Embedding modeli konfigürasyonu"""
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    batch_size: int = 32
    device: str = "cpu"
    normalize: bool = True


@dataclass
class ChromaDBConfig:
    """ChromaDB konfigürasyonu"""
    path: str = "./chromadb_data"
    collection_name: str = "research_papers"
    metric: str = "cosine"
    is_persistent: bool = True


@dataclass
class DataSourceConfig:
    """Veri kaynağı konfigürasyonu"""
    source_name: str
    enabled: bool = True
    api_key: Optional[str] = None
    rate_limit: int = 100  # İstek/saat
    batch_size: int = 50
    extra_params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DomainConfig:
    """Bir alan için tam konfigürasyon"""
    domain: DomainType
    name: str  # Türkçe ad
    description: str
    
    # Veritabanı ayarları
    chromadb_config: ChromaDBConfig
    embedding_config: EmbeddingConfig
    
    # Etkin veri kaynakları
    enabled_sources: List[DataSourceConfig]
    
    # Alan-spesifik ayarlar
    keywords: List[str]  # Arama anahtar kelimeleri
    min_paper_threshold: int = 100  # Min makale sayısı (araştırma boşluğu tespiti)
    
    # Temalar
    num_themes: int = 15
    theme_keywords: Dict[str, List[str]] = field(default_factory=dict)
    
    # LLM ayarları (opsiyonel)
    llm_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct"))
    use_rag: bool = True


# ============================================================================
# ÖNCEDENTANIMLı DOMAIN KONFİGÜRASYONLARI
# ============================================================================

HEALTH_CONFIG = DomainConfig(
    domain=DomainType.HEALTH,
    name="Sağlık Araştırması",
    description="Tıp, hemşirelik, diş hekimliği ve ilgili alanlardaki araştırmalar",
    
    chromadb_config=ChromaDBConfig(
        path="./chromadb_data",
        collection_name="health_papers"
    ),
    
    embedding_config=EmbeddingConfig(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    ),
    
    enabled_sources=[
        DataSourceConfig(
            source_name="PubMed",
            enabled=True,
            extra_params={"max_results": 5000, "search_term": "health"}
        ),
        DataSourceConfig(
            source_name="arXiv",
            enabled=True,
            extra_params={"categories": ["q-bio"]}
        ),
        DataSourceConfig(
            source_name="CrossRef",
            enabled=True,
            extra_params={"query": "medicine OR health"}
        )
    ],
    
    keywords=[
        "artificial intelligence", "healthcare", "diagnosis",
        "treatment", "patient", "disease", "clinical"
    ],
    
    min_paper_threshold=200,
    num_themes=15,
    
    theme_keywords={
        "AI ve Makine Öğrenmesi": ["artificial intelligence", "machine learning", "deep learning"],
        "Klinik Uygulamalar": ["clinical", "patient care", "treatment"],
        "Tanı ve Teşhis": ["diagnosis", "imaging", "detection"],
        "Genetik ve Genomik": ["genomic", "genetic", "gene therapy"],
    },
    
    llm_model=os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct"),
    use_rag=True
)

AI_CONFIG = DomainConfig(
    domain=DomainType.AI,
    name="Yapay Zeka Araştırması",
    description="Makine öğrenmesi, derin öğrenme, doğal dil işleme ve bilgisayar görünü",
    
    chromadb_config=ChromaDBConfig(
        path="./chromadb_data_ai",
        collection_name="ai_papers"
    ),
    
    embedding_config=EmbeddingConfig(
        model_name="sentence-transformers/all-mpnet-base-v2"
    ),
    
    enabled_sources=[
        DataSourceConfig(
            source_name="arXiv",
            enabled=True,
            extra_params={"categories": ["cs.AI", "cs.LG", "cs.NE"]}
        ),
        DataSourceConfig(
            source_name="CrossRef",
            enabled=True,
            extra_params={"query": "artificial intelligence OR machine learning"}
        )
    ],
    
    keywords=[
        "artificial intelligence", "machine learning", "deep learning",
        "neural networks", "natural language processing"
    ],
    
    min_paper_threshold=150,
    num_themes=12,
    
    llm_model=os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct"),
    use_rag=True
)

ECONOMICS_CONFIG = DomainConfig(
    domain=DomainType.ECONOMICS,
    name="İktisat Araştırması",
    description="Makroekonomik, mikroekonomik ve uygulamalı ekonomi çalışmaları",
    
    chromadb_config=ChromaDBConfig(
        path="./chromadb_data_econ",
        collection_name="economics_papers"
    ),
    
    embedding_config=EmbeddingConfig(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    ),
    
    enabled_sources=[
        DataSourceConfig(
            source_name="CrossRef",
            enabled=True,
            extra_params={"query": "economics OR economy OR economic policy"}
        )
    ],
    
    keywords=[
        "economics", "market", "finance", "trade", "GDP",
        "inflation", "monetary policy", "fiscal policy"
    ],
    
    min_paper_threshold=100,
    num_themes=10,
    
    llm_model=os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct"),
    use_rag=True
)

ENVIRONMENTAL_CONFIG = DomainConfig(
    domain=DomainType.ENVIRONMENTAL,
    name="Çevre Araştırması",
    description="Çevre koruma, iklim değişikliği ve sürdürülebilirlik araştırmaları",
    
    chromadb_config=ChromaDBConfig(
        path="./chromadb_data_env",
        collection_name="environmental_papers"
    ),
    
    embedding_config=EmbeddingConfig(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    ),
    
    enabled_sources=[
        DataSourceConfig(
            source_name="CrossRef",
            enabled=True,
            extra_params={"query": "environment OR climate OR sustainability"}
        )
    ],
    
    keywords=[
        "climate change", "environmental protection", "renewable energy",
        "biodiversity", "pollution", "sustainability"
    ],
    
    min_paper_threshold=150,
    num_themes=12,
    
    llm_model=os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct"),
    use_rag=True
)

# ============================================================================
# KONFIGÜRASYON YÖNETİCİSİ
# ============================================================================

class ConfigManager:
    """Farklı alanlar için konfigürasyonu yönet"""
    
    _configs = {
        DomainType.HEALTH: HEALTH_CONFIG,
        DomainType.AI: AI_CONFIG,
        DomainType.ECONOMICS: ECONOMICS_CONFIG,
        DomainType.ENVIRONMENTAL: ENVIRONMENTAL_CONFIG,
    }
    
    _current_domain: DomainType = DomainType.HEALTH
    
    @classmethod
    def get_config(cls, domain: Optional[DomainType] = None) -> DomainConfig:
        """Belirli alan için konfigürasyonu getir"""
        if domain is None:
            domain = cls._current_domain
        
        if domain not in cls._configs:
            raise ValueError(f"Tanımlanmamış alan: {domain}")
        
        return cls._configs[domain]
    
    @classmethod
    def set_domain(cls, domain: DomainType) -> None:
        """Aktif alanı değiştir"""
        if domain not in cls._configs:
            raise ValueError(f"Tanımlanmamış alan: {domain}")
        cls._current_domain = domain
    
    @classmethod
    def get_current_domain(cls) -> DomainType:
        """Aktif alan adını getir"""
        return cls._current_domain
    
    @classmethod
    def register_config(cls, domain: DomainType, config: DomainConfig) -> None:
        """Yeni alan konfigürasyonu ekle"""
        if domain in cls._configs:
            print(f"⚠️  {domain} zaten tanımlanmış, üzerine yazılıyor")
        cls._configs[domain] = config
    
    @classmethod
    def list_available_domains(cls) -> List[str]:
        """Mevcut tüm alanları listele"""
        return [d.value for d in cls._configs.keys()]
    
    @classmethod
    def get_config_dict(cls) -> Dict[str, Any]:
        """Mevcut konfigürasyonu sözlük olarak getir"""
        config = cls.get_config()
        return {
            "domain": config.domain.value,
            "name": config.name,
            "description": config.description,
            "embedding_model": config.embedding_config.model_name,
            "embedding_dim": config.embedding_config.embedding_dimension,
            "num_themes": config.num_themes,
            "sources": [s.source_name for s in config.enabled_sources if s.enabled],
            "min_paper_threshold": config.min_paper_threshold
        }


# ============================================================================
# BAŞLATMA MESAJLARI
# ============================================================================

if __name__ == "__main__":
    print("🔧 Konfigürasyon Yöneticisi Test Ediliyor\n")
    
    # Mevcut alanları listele
    print("📋 Mevcut Alanlar:")
    for domain in ConfigManager.list_available_domains():
        print(f"   - {domain}")
    
    # Sağlık alanını getir
    print("\n📊 Sağlık Alanı Konfigürasyonu:")
    health_config = ConfigManager.get_config(DomainType.HEALTH)
    print(f"   Alan: {health_config.name}")
    print(f"   Açıklama: {health_config.description}")
    print(f"   ChromaDB: {health_config.chromadb_config.collection_name}")
    print(f"   Temalar: {health_config.num_themes}")
    print(f"   Kaynaklar: {[s.source_name for s in health_config.enabled_sources if s.enabled]}")
    
    # AI alanına geç
    print("\n🤖 AI Alanına Geçiliyor...")
    ConfigManager.set_domain(DomainType.AI)
    ai_config = ConfigManager.get_config()
    print(f"   Aktif Alan: {ai_config.name}")
    print(f"   Embedding Model: {ai_config.embedding_config.model_name}")
