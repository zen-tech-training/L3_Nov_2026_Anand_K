
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy

from app.graph.state import BankingState
from app.graph.coordinator_agent_techniques.llm_based_coordinator import llm_based_coordinator, route_to_agent
from app.agents.service_agent import service_agent
from langgraph.prebuilt import ToolNode

from app.security.banking_guardrails import BankingGuardrails
from app.agents.accounts_agent import build_accounts_graph
from app.agents.transactions_agent import build_transactions_graph
from app.agents.enquiries_agent import build_enquires_graph
from app.agents.miscellaneous_agent import build_misc_graph

async def build_banking_graph(checkpointer):

    account_graph = build_accounts_graph()
    transaction_graph = build_transactions_graph()
    enquiry_graph = build_enquires_graph()
    misc_graph = build_misc_graph()

    graph = StateGraph(BankingState)

    # Input validation
    def validate_input(state):
        message = state["messages"][-1].content
        result = BankingGuardrails.validate_input(message)
        print(f'BankingGuardrails.validate_input result: {result}')
        if not result.allowed:
            return {
                "response": "Your request could not be processed.",
                "execution_status": "BLOCKED"
            }

        return {"execution_status": "VALIDATED"}

    def route_after_validation(state):

        if state.get("execution_status") == "BLOCKED":
            return "finish"

        return "coordinator"

    def fallback_node(state):
        return {
            "response": (
                "I can help with account information, "
                "transaction history and banking services. "
                "Could you clarify your request?"
            ),
            "execution_status": "COMPLETED"
        }

    graph.add_node("validate", validate_input)

    # Choose the required coordinator here: llm_based_coordinator
    graph.add_node("coordinator", llm_based_coordinator)
    # Every graph is a valid Node
    graph.add_node("accounts", account_graph, retry_policy=RetryPolicy(max_attempts=2))
    graph.add_node("transactions", transaction_graph)
    graph.add_node("enquiries", enquiry_graph)
    graph.add_node("miscellaneous", misc_graph)
    graph.add_node("fallback", fallback_node)

    graph.add_edge(START, "validate")
    graph.add_conditional_edges(
        "validate",
        route_after_validation,
        {
            "coordinator": "coordinator",
            "finish": END
        }
    )
    graph.add_conditional_edges(
        "coordinator",
        route_to_agent,
        {
            "accounts": "accounts",
            "transactions": "transactions",
            "enquiries": "enquiries",
            "miscellaneous": "miscellaneous",
            "fallback": "fallback"
        }
    )
    graph.add_edge("accounts", END)
    graph.add_edge("transactions", END)
    graph.add_edge("enquiries", END)
    graph.add_edge("miscellaneous", END)
    graph.add_edge("fallback", END)

    return graph.compile(checkpointer=checkpointer)

