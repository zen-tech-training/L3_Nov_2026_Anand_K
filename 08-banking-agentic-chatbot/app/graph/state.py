
from typing import Annotated, TypedDict, Optional, Literal, Any
from langchain_core.messages import AnyMessage, BaseMessage
from langgraph.graph import add_messages


class BankingState(TypedDict):

    # Conversation
    messages: list[BaseMessage, add_messages]
    #messages: Annotated[list[BaseMessage], add_messages]
    #messages: list[AnyMessage]

    # Trusted identity context, populated by API middleware
    customer_id: str
    auth_scopes: list[str]
    session_id: str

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

    # RAG
    documents: list[Any]
