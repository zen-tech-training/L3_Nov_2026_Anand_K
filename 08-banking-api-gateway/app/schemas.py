from pydantic import BaseModel, Field
from typing import Any, Optional


class AgentRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        description="User message for the AI agent"
    )

    conversation_id: Optional[str] = None

    metadata: Optional[dict[str, Any]] = None

class LoginRequest(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None

class AgentResponse(BaseModel):
    status: str
    response: Any
    conversation_id: Optional[str] = None

class ApprovalRequest(BaseModel):
    thread_id: str
    approved: bool
