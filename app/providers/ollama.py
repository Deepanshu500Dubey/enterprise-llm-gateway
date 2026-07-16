import httpx
import uuid
import time
from app.providers.base import BaseProvider
from app.models.request import ChatRequest
from app.models.response import ChatResponse, Choice, Message, Usage
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class OllamaProvider(BaseProvider):
    """Ollama local provider - free, offline inference"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "http://localhost:11434"
        # Models you have available
        self.supported_models = [
            "llama2",     
            "mistral", 
            "phi",
            "neural-chat", 
            "codellama",
            "llama3",
            "llama3.1"
        ]
    
    async def chat_completion(self, request: ChatRequest) -> ChatResponse:
        model = request.model or "llama2"
        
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
            "stream": False,
            "options": {
                "temperature": request.temperature or settings.temperature,
                "num_predict": request.max_tokens or settings.max_tokens,
            }
        }
        
        logger.info(f"Ollama request: model={model}, messages={len(messages)}")
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload
                )
                
                if response.status_code != 200:
                    error_detail = response.text
                    logger.error(f"Ollama API error: {error_detail}")
                    raise Exception(f"Ollama API error {response.status_code}: {error_detail}")
                
                data = response.json()
                
                # Estimate tokens (Ollama doesn't return token counts)
                prompt_tokens = sum(len(msg["content"]) for msg in messages) // 4
                completion_tokens = len(data.get("message", {}).get("content", "")) // 4
                
                return ChatResponse(
                    id=str(uuid.uuid4()),
                    model=model,
                    provider="ollama",
                    choices=[
                        Choice(
                            index=0,
                            message=Message(
                                role="assistant",
                                content=data.get("message", {}).get("content", "")
                            ),
                            finish_reason="stop"
                        )
                    ],
                    usage=Usage(
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        total_tokens=prompt_tokens + completion_tokens
                    ),
                    created=int(time.time()),
                    cache_hit=False,
                    cost=self.calculate_cost(prompt_tokens, completion_tokens)
                )
            except httpx.ConnectError:
                raise Exception("Ollama not running. Start with: ollama serve")
            except httpx.TimeoutException:
                raise Exception("Ollama request timed out")
            except Exception as e:
                logger.error(f"Ollama error: {str(e)}")
                raise Exception(f"Ollama error: {str(e)}")
    
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        # FREE!
        return 0.0
    
    def supports_model(self, model: str) -> bool:
        return any(model.startswith(m) for m in self.supported_models)