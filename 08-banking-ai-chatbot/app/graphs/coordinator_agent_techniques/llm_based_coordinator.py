
# Technique 2: LLM based coordinator

from typing import Literal
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama

llm = ChatOllama(model="llama3.2")

class RoutingDecision(BaseModel):
    agent: Literal[
        "accounts",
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
    2. enquiries: Enquiry about bank working timing, holiday,bank address
    3. transactions: Performs transactions like deposit, withdraw
    4. fallback: If no matching agent found.

    User prompt:
    {user_query}

    Note: 
    if you are asked for account details then select accounts agent only.
    if you are asked for deposit or withdraw transaction then select transactions agent only.
    If you are asked for bank working timing, holiday,bank address then select enquiries agent only.
    All other requests of users should be routed to fallback agent only.
    Select the most appropriate agent.
    """
    #print(f'LLM Routing prompt: {prompt}')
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
        "enquiries": "enquiries",
        "transactions": "transactions",
        "fallback": "fallback"
    }

    return routes.get(
        state.get("selected_agent"),
        "fallback"
    )
