from fastapi import APIRouter
from app.services.router import LLMRouter

router = APIRouter()
llm_router = LLMRouter()

@router.get("/providers")
async def provider_health():
    return await llm_health_check()

@router.get("/ping")
async def ping():
    return {"status": "ok"}

async def llm_health_check():
    return await llm_router.health_check_all()