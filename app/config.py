from pydantic_settings import BaseSettings
from typing import Optional, List
import os
from dotenv import load_dotenv
import json

# Load .env file
load_dotenv()

class Settings(BaseSettings):
    # API Keys
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    groq_api_key: Optional[str] = os.getenv("GROQ_API_KEY")
    
    # Gateway - Parse from environment
    gateway_api_keys: List[str] = []
    
    # Redis
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Defaults
    default_model: str = os.getenv("DEFAULT_MODEL", "llama-3.1-8b-instant")
    max_tokens: int = int(os.getenv("MAX_TOKENS", "1000"))
    temperature: float = float(os.getenv("TEMPERATURE", "0.7"))
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Parse gateway keys
        keys_str = os.getenv("GATEWAY_API_KEYS", "test-key-123")
        try:
            # Try JSON array format
            self.gateway_api_keys = json.loads(keys_str)
        except:
            # Fallback to comma-separated
            self.gateway_api_keys = [k.strip() for k in keys_str.split(",") if k.strip()]

settings = Settings()

def get_api_keys():
    """Get API keys from settings"""
    return settings.gateway_api_keys