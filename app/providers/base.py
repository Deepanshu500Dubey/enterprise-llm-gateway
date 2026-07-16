from abc import ABC, abstractmethod
from app.models.request import ChatRequest
from app.models.response import ChatResponse

class BaseProvider(ABC):
    def __init__(self):
        self.name = self.__class__.__name__.lower().replace("provider", "")
    
    @abstractmethod
    async def chat_completion(self, request: ChatRequest) -> ChatResponse:
        pass
    
    @abstractmethod
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        pass
    
    @abstractmethod
    def supports_model(self, model: str) -> bool:
        pass