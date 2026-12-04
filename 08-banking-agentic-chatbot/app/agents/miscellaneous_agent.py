
from langchain_core.messages import AIMessage, HumanMessage
from app.graph.state import BankingState
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from app.agents.mcp_client import call_search_info


misc_graph = None

async def misc_operations_node(state: BankingState) -> dict:
    """"Performs all activities like search a query over internet"""
    query = state["messages"][-1].content
    response = await call_search_info(query)

    return {"messages": [HumanMessage(response)], "execution_status": "COMPLETED"}

def build_misc_graph():
    misc_graph_builder = StateGraph(BankingState)
    misc_graph_builder.add_node("misc_operations", misc_operations_node)
    
    misc_graph_builder.add_edge(START, "misc_operations")
    misc_graph_builder.add_edge("misc_operations", END)
    
    global misc_graph
    misc_graph = misc_graph_builder.compile()
    return misc_graph

