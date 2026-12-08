"""
PLUGIN ARCHITECTURE: Embedding ve LLM Modelleri Yönetimi
Farklı embedding modellerini ve LLM'leri dinamik olarak yükleme ve değiştirme

Mimarisi:
- EmbeddingProvider: Embedding model provider'ları
- LLMProvider: LLM provider'ları
- PluginManager: Tüm plugin'leri yönet
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any, Tuple
from enum import Enum
import logging
import os
import json
import numpy as np


# ============================================================================
# PLUGIN TIPLERI
# ============================================================================

class ModelType(Enum):
    """Model türleri"""
    EMBEDDING = "embedding"
    LLM = "llm"
    TOKENIZER = "tokenizer"


# ============================================================================
# ABSTRACT EMBEDDING PROVIDER
# ============================================================================

class AbstractEmbeddingProvider(ABC):
    """
    Embedding sağlayıcılar için base class
    Farklı embedding modelleri plugged in olabilir
    """
    
    def __init__(self, model_name: str, embedding_dim: int):
        self.model_name = model_name
        self.embedding_dim = embedding_dim
        self.logger = logging.getLogger(f"EmbeddingProvider.{model_name}")
    
    @abstractmethod
    def encode(self, texts: List[str], normalize: bool = True) -> np.ndarray:
        """
        Metinleri vektörlere dönüştür
        
        Args:
            texts: Metin listesi
            normalize: L2 normalization uygula
        
        Returns:
            np.ndarray: Shape (n_texts, embedding_dim)
        """
        pass
    
    @abstractmethod
    def encode_single(self, text: str) -> np.ndarray:
        """Tekil metin encode et"""
        pass
    
    def get_info(self) -> Dict[str, Any]:
        """Model bilgilerini getir"""
        return {
            "model": self.model_name,
            "type": "embedding",
            "dimension": self.embedding_dim
        }


# ============================================================================
# ABSTRACT LLM PROVIDER
# ============================================================================

class AbstractLLMProvider(ABC):
    """
    LLM sağlayıcılar için base class
    Farklı LLM'ler plugged in olabilir
    """
    
    def __init__(self, model_name: str, max_tokens: int = 512):
        self.model_name = model_name
        self.max_tokens = max_tokens
        self.logger = logging.getLogger(f"LLMProvider.{model_name}")
    
    @abstractmethod
    def generate(self, prompt: str, temperature: float = 0.7) -> str:
        """
        Prompt'tan metin üret
        
        Args:
            prompt: Üretim istemi
            temperature: Yaratıcılık seviyesi (0.0-1.0)
        
        Returns:
            Üretilen metin
        """
        pass
    
    @abstractmethod
    def summarize(self, text: str, max_length: int = 100) -> str:
        """Metni özetle"""
        pass
    
    @abstractmethod
    def is_available(self) -> Tuple[bool, str]:
        """Model kullanılabilir mi?"""
        pass
    
    def get_info(self) -> Dict[str, Any]:
        """Model bilgilerini getir"""
        return {
            "model": self.model_name,
            "type": "llm",
            "max_tokens": self.max_tokens
        }


# ============================================================================
# PLUGIN YÖNETİCİSİ
# ============================================================================

class PluginManager:
    """
    Plugin yönetim sistemi
    Embedding ve LLM provider'ları kaydı ve yönetimi
    """
    
    _embedding_providers: Dict[str, type] = {}
    _llm_providers: Dict[str, type] = {}
    _instances: Dict[str, Any] = {}
    _current_embedding: Optional[str] = None
    _current_llm: Optional[str] = None
    
    @classmethod
    def register_embedding_provider(cls, name: str, provider_class: type) -> None:
        """Embedding provider kaydı yap"""
        if not issubclass(provider_class, AbstractEmbeddingProvider):
            raise TypeError(f"{provider_class} AbstractEmbeddingProvider'dan inherit etmeli")
        cls._embedding_providers[name] = provider_class
        logging.getLogger("PluginManager").info(f"✅ Embedding Provider {name} kaydedildi")
    
    @classmethod
    def register_llm_provider(cls, name: str, provider_class: type) -> None:
        """LLM provider kaydı yap"""
        if not issubclass(provider_class, AbstractLLMProvider):
            raise TypeError(f"{provider_class} AbstractLLMProvider'dan inherit etmeli")
        cls._llm_providers[name] = provider_class
        logging.getLogger("PluginManager").info(f"✅ LLM Provider {name} kaydedildi")
    
    @classmethod
    def load_embedding_provider(cls, name: str, **kwargs) -> AbstractEmbeddingProvider:
        """
        Embedding provider'ı yükle ve örneğini oluştur
        Bir defa yüklenen model cache'de kalır
        """
        if name not in cls._embedding_providers:
            raise ValueError(f"Embedding provider bulunamadı: {name}")
        
        # Cache kontrolü
        cache_key = f"embedding_{name}_{json.dumps(kwargs, sort_keys=True, default=str)}"
        if cache_key in cls._instances:
            cls._instances[f"embedding_{name}"] = cls._instances[cache_key]
            cls._current_embedding = name
            return cls._instances[cache_key]
        
        # Yeni provider oluştur
        provider_class = cls._embedding_providers[name]
        provider = provider_class(**kwargs)
        cls._instances[cache_key] = provider
        cls._instances[f"embedding_{name}"] = provider
        cls._current_embedding = name
        
        logging.getLogger("PluginManager").info(f"🔢 Embedding provider yüklendi: {name}")
        return provider
    
    @classmethod
    def load_llm_provider(cls, name: str, **kwargs) -> AbstractLLMProvider:
        """
        LLM provider'ı yükle
        Bir defa yüklenen model cache'de kalır
        """
        if name not in cls._llm_providers:
            raise ValueError(f"LLM provider bulunamadı: {name}")
        
        # Cache kontrolü
        cache_key = f"llm_{name}_{json.dumps(kwargs, sort_keys=True, default=str)}"
        if cache_key in cls._instances:
            cls._instances[f"llm_{name}"] = cls._instances[cache_key]
            cls._current_llm = name
            return cls._instances[cache_key]
        
        # Yeni provider oluştur
        provider_class = cls._llm_providers[name]
        provider = provider_class(**kwargs)
        cls._instances[cache_key] = provider
        cls._instances[f"llm_{name}"] = provider
        cls._current_llm = name
        
        logging.getLogger("PluginManager").info(f"🤖 LLM provider yüklendi: {name}")
        return provider
    
    @classmethod
    def get_embedding_provider(cls, name: str) -> AbstractEmbeddingProvider:
        """Yüklenmiş embedding provider'ı getir"""
        cache_key = f"embedding_{name}"
        if cache_key not in cls._instances:
            raise ValueError(f"Provider yüklenmemiş: {name}. Önce load_embedding_provider() çağırın")
        return cls._instances[cache_key]
    
    @classmethod
    def get_llm_provider(cls, name: str) -> AbstractLLMProvider:
        """Yüklenmiş LLM provider'ı getir"""
        cache_key = f"llm_{name}"
        if cache_key not in cls._instances:
            raise ValueError(f"Provider yüklenmemiş: {name}. Önce load_llm_provider() çağırın")
        return cls._instances[cache_key]
    
    @classmethod
    def get_current_embedding(cls) -> Optional[str]:
        """Aktif embedding provider'ı getir"""
        return cls._current_embedding
    
    @classmethod
    def get_current_llm(cls) -> Optional[str]:
        """Aktif LLM provider'ı getir"""
        return cls._current_llm
    
    @classmethod
    def list_embedding_providers(cls) -> List[str]:
        """Tüm embedding provider'larını listele"""
        return list(cls._embedding_providers.keys())
    
    @classmethod
    def list_llm_providers(cls) -> List[str]:
        """Tüm LLM provider'larını listele"""
        return list(cls._llm_providers.keys())
    
    @classmethod
    def get_provider_info(cls) -> Dict[str, Any]:
        """Aktif provider'lar hakkında bilgi getir"""
        embedding_info = {}
        llm_info = {}
        
        if cls._current_embedding:
            try:
                provider = cls.get_embedding_provider(cls._current_embedding)
                embedding_info = provider.get_info()
            except:
                pass
        
        if cls._current_llm:
            try:
                provider = cls.get_llm_provider(cls._current_llm)
                llm_info = provider.get_info()
            except:
                pass
        
        return {
            "embedding": embedding_info,
            "llm": llm_info,
            "available_embeddings": cls.list_embedding_providers(),
            "available_llms": cls.list_llm_providers()
        }
    
    @classmethod
    def unload_provider(cls, name: str, provider_type: str = "embedding") -> None:
        """Provider'ı bellekten kaldır"""
        if provider_type == "embedding":
            cache_key = f"embedding_{name}"
        else:
            cache_key = f"llm_{name}"
        
        if cache_key in cls._instances:
            del cls._instances[cache_key]
            logging.getLogger("PluginManager").info(f"🗑️  Provider kaldırıldı: {name}")


# ============================================================================
# HAZIR PROVIDER IMPLEMENTASYONLARI (MODÜLER)
# ============================================================================

class SentenceTransformerEmbeddingProvider(AbstractEmbeddingProvider):
    """
    Sentence-Transformers embedding provider
    (Opsiyonel - gerekli kütüphaneler yüklenmiş ise)
    """
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        super().__init__(model_name, embedding_dim=384)
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self.logger.info(f"✅ Model yüklendi: {model_name}")
        except ImportError:
            self.logger.error("sentence-transformers yüklü değil!")
            self.model = None
    
    def encode(self, texts: List[str], normalize: bool = True) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("Model yüklenmemiş")
        return self.model.encode(texts, normalize_embeddings=normalize)
    
    def encode_single(self, text: str) -> np.ndarray:
        embeddings = self.encode([text])
        return embeddings[0]


class OllamaLLMProvider(AbstractLLMProvider):
    """
    Ollama LLM provider
    (Opsiyonel - Ollama servisi çalışıyor ise)
    """
    
    def __init__(self, model_name: str = None, base_url: str = None):
        model_name = model_name or os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct")
        base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        super().__init__(model_name, max_tokens=512)
        self.base_url = base_url
        try:
            import requests
            self.requests = requests
            available, msg = self.is_available()
            if available:
                self.logger.info(f"✅ Ollama kullanılabilir: {model_name}")
            else:
                self.logger.warning(f"⚠️  Ollama not available: {msg}")
        except ImportError:
            self.logger.error("requests kütüphanesi yüklü değil!")
    
    def generate(self, prompt: str, temperature: float = 0.7) -> str:
        try:
            response = self.requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "options": {"temperature": temperature, "num_predict": self.max_tokens},
                    "think": False,
                    "stream": False
                },
                timeout=60
            )
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                return f"Error: {response.status_code}"
        except Exception as e:
            self.logger.error(f"Generate hatası: {e}")
            return ""
    
    def summarize(self, text: str, max_length: int = 100) -> str:
        prompt = f"Aşağıdaki metni {max_length} kelimeyle özetle:\n\n{text}"
        return self.generate(prompt)
    
    def is_available(self) -> Tuple[bool, str]:
        try:
            response = self.requests.get(f"{self.base_url}/api/tags", timeout=5)
            models = [item["name"] for item in response.json().get("models", [])] if response.status_code == 200 else []
            available = self.model_name in models or (":" not in self.model_name and self.model_name + ":latest" in models)
            return available, "Ollama modeli hazır" if available else "Seçili Ollama modeli bulunamadı"
        except Exception as e:
            return False, f"Ollama servisi erişilemiyor: {str(e)}"


# ============================================================================
# BAŞLATMA MESAJLARI
# ============================================================================

if __name__ == "__main__":
    print("🔌 Plugin Manager Test Ediliyor\n")
    
    # Provider'ları kaydı yap
    print("📋 Provider'ları Kaydı Yapılıyor...")
    PluginManager.register_embedding_provider(
        "sentence-transformers",
        SentenceTransformerEmbeddingProvider
    )
    PluginManager.register_llm_provider(
        "ollama",
        OllamaLLMProvider
    )
    
    print(f"✅ Embedding Provider'lar: {PluginManager.list_embedding_providers()}")
    print(f"✅ LLM Provider'lar: {PluginManager.list_llm_providers()}")
    
    # Provider bilgilerini göster
    print("\n📊 Provider Bilgileri:")
    info = PluginManager.get_provider_info()
    print(f"   Available Embeddings: {info['available_embeddings']}")
    print(f"   Available LLMs: {info['available_llms']}")
    
    print("\n✅ Plugin Manager test edildi!")
