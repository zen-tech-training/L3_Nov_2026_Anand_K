
from typing import Annotated, TypedDict, Optional, Literal, Any
from langchain_core.messages import AnyMessage, BaseMessage
from langgraph.graph import add_messages


class BankingState(TypedDict):

    # Conversation
    messages: list[BaseMessage, add_messages]

    # Trusted identity context, populated by API middleware
    customer_id: str
    auth_scopes: list[str]
    session_id: str

    documents: list[Any]
    
    # Workflow information
    intent: Literal[
        "ACCOUNT",
        "TRANSACTION",
        "SERVICE",
        "UNKNOWN"
    ]

    selected_agent: str

    # Execution
    tool_result: Optional[dict]
    response: Optional[str]

    # Reliability
    retry_count: int
    error_code: Optional[str]
    execution_status: str

    # Human approval
    approval_required: bool
    approval_status: str

    # Security
    security_flags: list[str]
