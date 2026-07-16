import redis
import json
import hashlib
import numpy as np
import time
from typing import Optional, Dict, Any
from sentence_transformers import SentenceTransformer
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class SemanticCache:
    """Semantic cache using Redis and sentence embeddings"""
    
    def __init__(self):
        self.redis_client = None
        self.model = None
        self.similarity_threshold = 0.85
        self.ttl = 3600
        self.enabled = False
        
        try:
            # Connect to Redis
            self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
            self.redis_client.ping()
            
            # Load embedding model
            try:
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
                self.enabled = True
                logger.info("✅ Semantic cache enabled")
            except Exception as e:
                logger.warning(f"⚠️ Failed to load embedding model: {e}")
                
        except Exception as e:
            logger.warning(f"⚠️ Redis not available: {e}")
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text"""
        if self.model:
            return self.model.encode(text)
        return np.array([])
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity"""
        if len(a) == 0 or len(b) == 0:
            return 0.0
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    def _generate_key(self, model: str, messages: list) -> str:
        """Generate cache key"""
        content = json.dumps({
            "model": model,
            "messages": messages
        }, sort_keys=True)
        return f"cache:{hashlib.md5(content.encode()).hexdigest()}"
    
    async def get(self, model: str, messages: list) -> Optional[Dict[str, Any]]:
        """Get cached response if semantically similar"""
        if not self.enabled:
            return None
            
        try:
            query_text = messages[-1]["content"]
            query_embedding = self._get_embedding(query_text)
            
            if len(query_embedding) == 0:
                return None
            
            # Get all cache entries
            pattern = f"cache:*"
            keys = self.redis_client.keys(pattern)
            
            if not keys:
                return None
            
            best_match = None
            best_score = 0
            
            for key in keys[:20]:  # Limit search
                cached_data = self.redis_client.get(key)
                if cached_data:
                    data = json.loads(cached_data)
                    # Check if same model
                    if data.get("model") != model:
                        continue
                        
                    cached_embedding = np.array(data.get("embedding", []))
                    if len(cached_embedding) > 0:
                        similarity = self._cosine_similarity(query_embedding, cached_embedding)
                        
                        if similarity > self.similarity_threshold and similarity > best_score:
                            best_score = similarity
                            best_match = data.get("response")
            
            if best_match:
                logger.info(f"✅ Cache HIT! Similarity: {best_score:.2f}")
                return json.loads(best_match)
            
            return None
                
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(self, model: str, messages: list, response: Dict[str, Any]) -> None:
        """Store response in cache"""
        if not self.enabled:
            return
            
        try:
            query_text = messages[-1]["content"]
            embedding = self._get_embedding(query_text)
            
            if len(embedding) == 0:
                return
            
            cache_data = {
                "model": model,
                "embedding": embedding.tolist(),
                "response": json.dumps(response),
                "timestamp": time.time()
            }
            
            cache_key = self._generate_key(model, messages)
            self.redis_client.setex(
                cache_key,
                self.ttl,
                json.dumps(cache_data)
            )
            
            logger.info(f"✅ Cached response for model: {model}")
            
        except Exception as e:
            logger.error(f"Cache set error: {e}")