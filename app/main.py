from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import chat, health
from app.middleware.headers import RateLimitHeadersMiddleware
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Enterprise LLM Gateway",
    description="Production-ready API Gateway for Large Language Models",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limit headers middleware
app.add_middleware(RateLimitHeadersMiddleware)

# Include routers
app.include_router(chat.router, prefix="/v1", tags=["chat"])
app.include_router(health.router, prefix="/v1", tags=["health"])

# Root endpoint
@app.get("/")
async def root():
    return {
        "service": "Enterprise LLM Gateway",
        "status": "healthy",
        "version": "1.0.0",
        "docs": "/docs",
        "providers": ["groq", "ollama"],
        "features": {
            "rate_limiting": "enabled",
            "semantic_caching": "enabled",
            "multi_provider": "enabled",
            "cost_tracking": "enabled"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )