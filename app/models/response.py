from pydantic import BaseModel
from typing import Optional, List
from app.models.request import Message

class Choice(BaseModel):
    index: int
    message: Message
    finish_reason: str

class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    
class ChatResponse(BaseModel):
    id: str
    model: str
    provider: str
    choices: List[Choice]
    usage: Usage
    created: int
    cache_hit: bool = False
    cost: float = 0.0