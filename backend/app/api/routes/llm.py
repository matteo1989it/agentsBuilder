
from typing import Any, Dict
from fastapi import HTTPException, APIRouter
import litellm
from litellm import get_valid_models

router = APIRouter(prefix="/api/llm", tags=["llm"])


@router.post("/generate") 
async def generate(payload: Dict[str, Any]): 
    prov = payload.get('provider') 
    mdl = payload.get('model') 
    prompt = payload.get('prompt') 
    temperature = float(payload.get('temperature', 0.7)) 
    max_tokens = payload.get('max_tokens') 
    result = get_valid_models() 
    if 'error' in result: 
        raise HTTPException(status_code=400, detail=result['error'])
    return result

@router.get("/health")
async def health():
    return {"status": "ok", "providers": [p for p in litellm.provider_list]}