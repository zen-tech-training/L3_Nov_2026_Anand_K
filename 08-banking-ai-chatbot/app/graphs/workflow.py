# STEP 3 - Bind nodes together using Edges
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from app.graphs.state import BankingState
from app.security.guardrails import BankingGuardrails
from app.graphs.coordinator_agent_techniques.llm_based_coordinator import llm_based_coordinator, route_to_agent
from app.agents.accounts_agent import build_account_graph
from app.agents.enquiries_agent import build_enquires_graph
from app.agents.transactions_agent import build_transactions_graph

banking_graph = None
account_graph = None
enquiry_graph = None
transaction_graph = None

def build_banking_graph(checkpointer):
    banking_graph_builder = StateGraph(BankingState)
    account_graph = build_account_graph(checkpointer)
    enquiry_graph = build_enquires_graph(checkpointer)
    transaction_graph = build_transactions_graph(checkpointer)
    
    def validate_input(state: BankingState):
        message = state['messages'][-1].content
        result = BankingGuardrails.validate_input(message)
        if not result.allowed:
            return {
                "response": "Your request cannot be processed due to security restrictions.",
                "execution_status": "BLOCKED"
            }
        return {
            "execution_status": "VALIDATED"
        }

    def route_after_validate(state: BankingState):
        if state['execution_status'] == "BLOCKED":
            return END
        else:
            return "coordinator"

    async def accounts_node(state: BankingState):
        return await account_graph.ainvoke(state)

    async def enquiries_node(state: BankingState):
        return await enquiry_graph.ainvoke(state)
    async def transactions_node(state: BankingState):
        return await transaction_graph.ainvoke(state)
    
    def fallback_node(state: BankingState):
        return {
            "response": "Sorry, I cannot process your request at this time.",
            "execution_status": "COMPLETED"
        }
    
    # Node registration
    banking_graph_builder.add_node("validate", validate_input)
    banking_graph_builder.add_node("coordinator", llm_based_coordinator)
    banking_graph_builder.add_node("fallback", fallback_node)
    banking_graph_builder.add_node("accounts", accounts_node)
    banking_graph_builder.add_node("enquiries", enquiries_node)
    banking_graph_builder.add_node("transactions", transactions_node)

    # Add edges to nodes
    #banking_graph_builder.add_edge(START, "validate")
    #banking_graph_builder.add_edge("validate", "transactions")

    banking_graph_builder.add_edge(START, "transactions")

    #banking_graph_builder.add_edge("fallback", END)
    #banking_graph_builder.add_edge("accounts", END)
    banking_graph_builder.add_edge("transactions", END)
    #banking_graph_builder.add_edge("enquiries", END)

    global banking_graph
    banking_graph = banking_graph_builder.compile(checkpointer=checkpointer)
    return banking_graph
