
# Technique 2: LLM based coordinator

from typing import Literal
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama

#llm = ChatOllama(model="gpt-oss:120b-cloud")
llm = ChatOllama(model="llama3.2")

class RoutingDecision(BaseModel):
    agent: Literal[
        "accounts",
        "transactions",
        "enquiries",
        "miscellaneous",
        "fallback"
    ] = Field(description="Agent best suited for the request")

    reasoning: str = Field(
        description="Brief explanation for selecting this agent"
    )

router_llm = llm.with_structured_output(RoutingDecision)


def llm_based_coordinator(state):

    user_query = state["messages"][-1].content.lower()

    prompt = f"""
    You are an intelligent coordinator.

    Available agents:

    1. accounts: Account details, balance enquiry.
    2. transactions: Withdraw the amount, Deposit the amount, Approval of transaction
    3. enquiries: Enquiries like bank working hours, bank holiday, bank address etc.
    4. miscellaneous: General search queries like what is the bank rapo rate, top FD interest rate banks etc.
    5. fallback: If no matching agent found.

    User prompt:
    {user_query}

    Note: if you are asked for account details then select accounts agent only.
    If you are asked for deposit or withdraw then select transactions agent only.
    If you are asked for working hours, address or bank holiday then select enquiries agent only.
    If you are asked for bank rapo rate, top FD interest rate banks then select miscellaneous agent only.
    All other requests of users should be routed to fallback agent only.
    Select the most appropriate agent.
    """
    decision = router_llm.invoke(prompt)
    print(f'LLM Routing decision: {decision}')
    return {
        "selected_agent": decision.agent,
        "reasoning": decision.reasoning,
        "retry_count": 0,
        "execution_status": "STARTED",
        "messages": state["messages"]
    }



def route_to_agent(state):

    routes = {
        "accounts": "accounts",
        "transactions": "transactions",
        "enquiries": "enquiries",
        "miscellaneous": "miscellaneous",
        "fallback": "fallback"
    }

    return routes.get(
        state.get("selected_agent"),
        "fallback"
    )
