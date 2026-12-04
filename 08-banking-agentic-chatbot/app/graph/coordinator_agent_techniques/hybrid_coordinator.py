from typing import TypedDict, Literal
from pydantic import BaseModel
from langchain_ollama import ChatOllama

class HybridState(TypedDict):
    user_input: str
    selected_agent: str
    routing_method: str


class AgentDecision(BaseModel):
    agent: Literal[
        "account",
        "transaction"
    ]


llm = ChatOllama(
    model="llama3.2",
    temperature=0
)

classifier = llm.with_structured_output(AgentDecision)


def hybrid_coordinator(state):

    prompt = state["user_input"].lower()

    # Stage 1: Rule-based routing

    if "execute this sql" in prompt:
        return {
            "selected_agent": "account",
            "routing_method": "rules"
        }

    # Stage 2: Semantic routing

    results = vector_store.similarity_search_with_score(
        state["user_input"],
        k=1
    )

    document, distance = results[0]

    # Example threshold: calibrate on your dataset.
    if distance < 0.35:
        return {
            "selected_agent": document.metadata["agent"],
            "routing_method": "semantic"
        }

    # Stage 3: LLM fallback

    decision = classifier.invoke(f"""
    You are an expert coordinator.

    Choose the best agent for this request.

    account: Account related queries.
    transaction: Transaction related operations.

    User request: {state['user_input']}
    """)

    return {
        "selected_agent": decision.agent,
        "routing_method": "llm"
    }