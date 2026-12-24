
from typing import Literal, Optional
from pydantic import BaseModel, Field


class AtlasResponse(BaseModel):
    success: bool
    intent: Literal["claim_lookup", "member_lookup", "policy", "general", "unknown"]  
    strategy: Literal["deterministic", "llm", "rag", "deny", "none"]  
    answer: str = ""
    model: Optional[str] = None
    sources: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(default=0.0, ge=0)
    error: Optional[str] = None