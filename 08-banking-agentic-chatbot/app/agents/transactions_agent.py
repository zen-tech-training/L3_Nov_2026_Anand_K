
from langchain_core.messages.tool import ToolMessage
from langchain_core.messages import AIMessage, SystemMessage
from langgraph.prebuilt import ToolNode
from app.graph.state import BankingState
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from langchain.tools import tool
from langchain_ollama import ChatOllama
from langgraph.types import Command, interrupt
from app.graph.data import accounts_data


@tool
def deposit(customer_id: int, amount: int) -> str:
    """Performs the transaction to deposit the amount into user's account"""
    print("deposit() called")
    transaction = next((transaction for transaction in accounts_data if transaction["customer_id"] == customer_id), None)
    if transaction:
        transaction['balance'] = transaction['balance'] + amount
        return f"customer_id: {transaction['customer_id']}, balance: {transaction['balance']}"
    return "Customer not found"

@tool
def withdraw(customer_id: int, amount: int) -> str:
    """Performs the transaction to withdraw the amount from user's account"""
    print("withdraw() called")
    transaction = next((transaction for transaction in accounts_data if transaction["customer_id"] == customer_id), None)
    if transaction:
        if transaction['balance'] < amount:
            return "Not enough balance in your account"
        else:
            transaction['balance'] = transaction['balance'] - amount
            return f"customer_id: {transaction['customer_id']}, balance: {transaction['balance']}"
    return "Customer not found"

ALL_TOOLS = [deposit, withdraw]
SENSITIVE_TOOLS = {"withdraw"}

model = ChatOllama(model="llama3.2")
model_with_tools = model.bind_tools(ALL_TOOLS)
transaction_graph = None

HITL_SYSTEM_PROMPT = SystemMessage(content=(
    "You have access to deposit and withdraw. "
    "When the user asks to withdraw the amount, immediately call the withdraw "
    "tool with the requested amount - do not ask the user to confirm "
    "in plain text first. A human reviewer approves or denies the withdraw "
    "automatically before it executes, so your job is only to call the tool."
))


def transaction_operations_node(state: BankingState) -> dict:
    """"Performs all transaction related operations like deposit, withdraw etc."""
    response = model_with_tools.invoke([HITL_SYSTEM_PROMPT] + state["messages"])
    return {"messages": [response], "execution_status": "COMPLETED"}

def route_after_transaction_node(state: BankingState) -> str:
    """Route to tools only when model produces tool calls"""
    last_message = state['messages'][-1]
    tool_calls = getattr(last_message, "tool_calls", None)
    if not tool_calls:
        return END
    if any(tool_call["name"] in SENSITIVE_TOOLS for tool_call in tool_calls):
        return "human_review"
    return "tools"

def human_review_node(state:BankingState) -> Command:
    """Pauses the graph and ask a human to approve the pending sensitive tool call."""
    last_message = state['messages'][-1]
    tool_call = last_message.tool_calls[0] # withdraw tool
    print('Interruption is about to begin...')
    decision = interrupt({
        "question": "Shall I withdraw the amount from your account?",
        "tool": tool_call["name"],
        "args": tool_call["args"]
    })
    print(f'Decision: {decision}')
    if decision == "approve":
        return Command(goto="tools")
    denial = ToolMessage(
        content="User rejected the withdraw action",
        tool_call_id=tool_call["id"]
    )
    
    return Command(goto="transaction_operations", update={"messages": [denial]})

def build_transactions_graph():
    transaction_graph_builder = StateGraph(BankingState)
    transaction_graph_builder.add_node("transaction_operations", transaction_operations_node)
    transaction_graph_builder.add_node("route_after_transaction", route_after_transaction_node)
    transaction_graph_builder.add_node("human_review", human_review_node);
    transaction_graph_builder.add_node("tools", ToolNode(ALL_TOOLS))
    
    transaction_graph_builder.add_edge(START, "transaction_operations")
    transaction_graph_builder.add_conditional_edges(
        "transaction_operations",
        route_after_transaction_node,
        {
            "human_review": "human_review",
            "tools": "tools",
            END: END
        }
    )
    transaction_graph_builder.add_edge("tools", "transaction_operations")

    global transaction_graph
    transaction_graph = transaction_graph_builder.compile()
    return transaction_graph

