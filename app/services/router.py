from typing import List, Optional
from app.providers.base import BaseProvider
from app.providers.groq import GroqProvider
from app.providers.ollama import OllamaProvider
from app.models.request import ChatRequest
from app.models.response import ChatResponse
from app.cache.semantic import SemanticCache
from app.config import settings
from app.services.retry import retry_manager
import logging

logger = logging.getLogger(__name__)

class LLMRouter:
    """Smart router with caching, fallback, and cost optimization"""




    async def _route_to_provider(self, request: ChatRequest) -> ChatResponse:
        """Route request to provider with retry logic"""
        
        # If specific provider requested
        if request.provider:
            provider = self._get_provider(request.provider)
            if provider:
                logger.info(f"🎯 Using specific provider: {request.provider}")
                # Wrap with retry
                return await retry_manager.execute_with_retry(
                    provider.chat_completion,
                    request
                )
            raise ValueError(f"Provider '{request.provider}' not found")
        
        # Find suitable providers
        suitable = self._get_suitable_providers(request)
        if not suitable:
            raise ValueError(f"No suitable providers found for model: {request.model}")
        
        # Use cheapest if requested
        if request.min_cost:
            suitable = sorted(suitable, key=lambda p: p.calculate_cost(100, 100))
            logger.info(f"💰 Using cheapest provider: {suitable[0].name}")
        
        # Try providers with retry and fallback
        last_error = None
        for i, provider in enumerate(suitable):
            try:
                logger.info(f"🔄 Trying provider: {provider.name}")
                # Wrap with retry logic
                return await retry_manager.execute_with_retry(
                    provider.chat_completion,
                    request
                )
            except Exception as e:
                last_error = e
                logger.error(f"❌ Provider {provider.name} failed after retries: {str(e)}")
                if i == len(suitable) - 1:
                    raise
        
        raise ValueError(f"All providers failed. Last error: {last_error}")
    
    def __init__(self):
        self.providers: List[BaseProvider] = []
        self.cache = None
        
        # Initialize cache
        try:
            self.cache = SemanticCache()
            if self.cache.enabled:
                logger.info("✅ Cache enabled")
            else:
                logger.warning("⚠️ Cache is disabled")
        except Exception as e:
            logger.warning(f"⚠️ Cache initialization failed: {e}")
        
        self._initialize_providers()
    
    def _initialize_providers(self):
        """Initialize available providers"""
        providers = []
        
        # Add Groq if API key is set
        if settings.groq_api_key:
            try:
                providers.append(GroqProvider())
                logger.info("✅ Groq provider initialized")
            except Exception as e:
                logger.warning(f"⚠️ Failed to initialize Groq: {e}")
        
        # Add Ollama (always try)
        try:
            providers.append(OllamaProvider())
            logger.info("✅ Ollama provider initialized")
        except Exception as e:
            logger.warning(f"⚠️ Failed to initialize Ollama: {e}")
        
        self.providers = providers
        logger.info(f"Total providers: {len(self.providers)}: {[p.name for p in self.providers]}")
    
    async def route_request(self, request: ChatRequest) -> ChatResponse:
        """Route request with caching"""
        
        # Prepare cache data
        model = request.model or settings.default_model
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        
        # 1. Check cache first
        if self.cache and self.cache.enabled and not request.stream:
            try:
                logger.info(f"🔍 Checking cache for model: {model}")
                cached_response = await self.cache.get(model, messages)
                
                if cached_response:
                    logger.info("✅ Returning cached response")
                    response = ChatResponse(**cached_response)
                    response.cache_hit = True
                    return response
                else:
                    logger.info("❌ Cache MISS - will call provider")
            except Exception as e:
                logger.error(f"Cache get error: {e}")
        
        # 2. Route to provider
        response = await self._route_to_provider(request)
        
        # 3. Cache the response
        if self.cache and self.cache.enabled and not request.stream:
            try:
                logger.info(f"💾 Caching response for model: {model}")
                await self.cache.set(model, messages, response.dict())
                logger.info("✅ Cache save attempted")
            except Exception as e:
                logger.error(f"Cache set error: {e}")
        
        return response
    
    async def _route_to_provider(self, request: ChatRequest) -> ChatResponse:
        """Route request to the best available provider"""
        
        # If specific provider requested
        if request.provider:
            provider = self._get_provider(request.provider)
            if provider:
                logger.info(f"🎯 Using specific provider: {request.provider}")
                return await provider.chat_completion(request)
            raise ValueError(f"Provider '{request.provider}' not found")
        
        # Find suitable providers
        suitable = self._get_suitable_providers(request)
        if not suitable:
            raise ValueError(f"No suitable providers found for model: {request.model}")
        
        # Use cheapest if requested
        if request.min_cost:
            suitable = sorted(suitable, key=lambda p: p.calculate_cost(100, 100))
            logger.info(f"💰 Using cheapest provider: {suitable[0].name}")
        
        # Try providers with fallback
        last_error = None
        for i, provider in enumerate(suitable):
            try:
                logger.info(f"🔄 Trying provider: {provider.name}")
                return await provider.chat_completion(request)
            except Exception as e:
                last_error = e
                logger.error(f"❌ Provider {provider.name} failed: {str(e)}")
                if i == len(suitable) - 1:
                    raise
        
        raise ValueError(f"All providers failed. Last error: {last_error}")
    
    def _get_provider(self, name: str) -> Optional[BaseProvider]:
        """Get provider by name"""
        for provider in self.providers:
            if provider.name.lower() == name.lower():
                return provider
        return None
    
    def _get_suitable_providers(self, request: ChatRequest) -> List[BaseProvider]:
        """Get providers that support the requested model"""
        suitable = []
        for provider in self.providers:
            if request.model:
                if provider.supports_model(request.model):
                    suitable.append(provider)
            else:
                suitable.append(provider)
        return suitable