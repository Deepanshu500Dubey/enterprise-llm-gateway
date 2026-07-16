from pydantic import BaseModel, Field
from typing import Optional, List

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]
    model: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False
    user: Optional[str] = None
    
    # For routing
    provider: Optional[str] = None
    min_cost: Optional[bool] = False
    
    # For caching
    cache_ttl: Optional[int] = 3600