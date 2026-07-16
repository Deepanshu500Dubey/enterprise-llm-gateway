import openai
import uuid
import time
from app.providers.base import BaseProvider
from app.models.request import ChatRequest
from app.models.response import ChatResponse, Choice, Message, Usage
from app.config import settings

class OpenAIProvider(BaseProvider):
    def __init__(self):
        super().__init__()
        self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.supported_models = ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo-preview"]
        
    async def chat_completion(self, request: ChatRequest) -> ChatResponse:
        model = request.model or settings.default_model
        
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                max_tokens=request.max_tokens or settings.max_tokens,
                temperature=request.temperature or settings.temperature,
            )
            
            return ChatResponse(
                id=response.id,
                model=response.model,
                provider="openai",
                choices=[
                    Choice(
                        index=0,
                        message=Message(
                            role=response.choices[0].message.role,
                            content=response.choices[0].message.content
                        ),
                        finish_reason=response.choices[0].finish_reason
                    )
                ],
                usage=Usage(
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=response.usage.completion_tokens,
                    total_tokens=response.usage.total_tokens
                ),
                created=int(time.time()),
                cache_hit=False,
                cost=self.calculate_cost(
                    response.usage.prompt_tokens,
                    response.usage.completion_tokens
                )
            )
        except Exception as e:
            raise Exception(f"OpenAI error: {str(e)}")
    
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        costs = {
            "gpt-3.5-turbo": {"prompt": 0.0015, "completion": 0.002},
            "gpt-4": {"prompt": 0.03, "completion": 0.06},
            "gpt-4-turbo-preview": {"prompt": 0.01, "completion": 0.03}
        }
        pricing = costs.get(self.name, costs["gpt-3.5-turbo"])
        return (prompt_tokens / 1000 * pricing["prompt"]) + (completion_tokens / 1000 * pricing["completion"])
    
    def supports_model(self, model: str) -> bool:
        return model in self.supported_models