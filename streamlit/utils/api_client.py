import requests
import json
from typing import Dict, Any, Optional
import streamlit as st

class GatewayClient:
    """Client for the LLM Gateway API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.api_key = "test-key-123"  # Default, can be changed
    
    def set_api_key(self, api_key: str):
        self.api_key = api_key
    
    def _headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json"
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Check gateway health"""
        try:
            response = requests.get(f"{self.base_url}/health")
            return response.json()
        except:
            return {"status": "unhealthy", "error": "Cannot connect"}
    
    def provider_health(self) -> Dict[str, Any]:
        """Check provider health"""
        try:
            response = requests.get(f"{self.base_url}/v1/providers")
            return response.json()
        except:
            return {}
    
    def chat_completion(self, messages: list, model: str, min_cost: bool = False) -> Dict[str, Any]:
        """Send chat completion request"""
        payload = {
            "messages": messages,
            "model": model,
            "min_cost": min_cost
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                return {"success": False, "error": response.json().get("detail", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_models(self) -> list:
        """Get available models"""
        # Currently we support these models
        return [
            "llama-3.1-8b-instant",
            "llama3-8b-8192",
            "llama3-70b-8192",
            "gemma-7b-it",
            "llama2"
        ]
    
    def get_providers(self) -> list:
        """Get available providers"""
        try:
            response = requests.get(f"{self.base_url}/")
            data = response.json()
            return data.get("providers", ["groq", "ollama"])
        except:
            return ["groq", "ollama"]