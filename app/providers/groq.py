import httpx
import time
import json
from app.providers.base import BaseProvider
from app.models.request import ChatRequest
from app.models.response import ChatResponse, Choice, Message, Usage
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class GroqProvider(BaseProvider):
    """Groq API provider - fastest inference"""
    
    def __init__(self):
        super().__init__()
        self.api_key = settings.groq_api_key
        self.base_url = "https://api.groq.com/openai/v1"
        # ONLY confirmed working models
        self.supported_models = [
            "llama-3.1-8b-instant",     # ✅ Confirmed working
            "llama3-8b-8192",            # Legacy 8B
            "llama3-70b-8192",           # Legacy 70B
            "gemma-7b-it",               # Original Gemma
        ]
    
    async def chat_completion(self, request: ChatRequest) -> ChatResponse:
        # Use default model if none specified
        model = request.model or "llama-3.1-8b-instant"
        
        if not self.api_key:
            raise Exception("GROQ_API_KEY not configured")
        
        # Convert messages
        messages = []
        for msg in request.messages:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })
        
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": request.max_tokens or settings.max_tokens,
            "temperature": request.temperature or settings.temperature,
        }
        
        logger.info(f"Groq request: model={model}, messages={len(messages)}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json=payload
                )
                
                if response.status_code != 200:
                    error_detail = response.text
                    logger.error(f"Groq API error: {error_detail}")
                    raise Exception(f"Groq API error {response.status_code}: {error_detail}")
                
                data = response.json()
                
                return ChatResponse(
                    id=data.get("id", ""),
                    model=data.get("model", model),
                    provider="groq",
                    choices=[
                        Choice(
                            index=choice.get("index", 0),
                            message=Message(
                                role=choice["message"]["role"],
                                content=choice["message"]["content"]
                            ),
                            finish_reason=choice.get("finish_reason", "stop")
                        )
                        for choice in data.get("choices", [])
                    ],
                    usage=Usage(
                        prompt_tokens=data["usage"]["prompt_tokens"],
                        completion_tokens=data["usage"]["completion_tokens"],
                        total_tokens=data["usage"]["total_tokens"]
                    ),
                    created=int(time.time()),
                    cache_hit=False,
                    cost=self.calculate_cost(
                        data["usage"]["prompt_tokens"],
                        data["usage"]["completion_tokens"]
                    )
                )
            except httpx.TimeoutException:
                raise Exception("Groq request timed out")
            except httpx.HTTPStatusError as e:
                raise Exception(f"Groq HTTP error {e.response.status_code}: {e.response.text}")
            except Exception as e:
                logger.error(f"Groq error: {str(e)}")
                raise Exception(f"Groq error: {str(e)}")
    
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        # Llama 3.1 8B pricing: ~$0.00005/1K input, $0.00008/1K output
        return (prompt_tokens + completion_tokens) / 1000 * 0.00005
    
    def supports_model(self, model: str) -> bool:
        return model in self.supported_models