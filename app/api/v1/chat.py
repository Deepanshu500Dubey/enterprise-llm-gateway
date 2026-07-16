from fastapi import APIRouter, Depends, HTTPException
from app.models.request import ChatRequest
from app.models.response import ChatResponse
from app.services.router import LLMRouter
from app.middleware.auth import verify_api_key
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

llm_router = LLMRouter()

@router.post("/chat/completions", response_model=ChatResponse)
async def chat_completion(
    request: ChatRequest,
    api_key: str = Depends(verify_api_key)
):
    try:
        response = await llm_router.route_request(request)
        return response
    except Exception as e:
        logger.error(f"Request failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))