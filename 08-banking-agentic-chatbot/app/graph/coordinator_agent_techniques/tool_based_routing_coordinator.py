# Below code is a pseudo code of Tool-based routing technique for coordinator agents.
# You need to make necessary changes to use the code for your application.

from langchain.tools import tool
from langchain_openai import ChatOllama
from langgraph.prebuilt import ToolNode, tools_condition
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

@tool
def call_account_agent(request: str):
    """For account related queries"""
    return account_agent.invoke({
        "user_input": request
    })


@tool
def call_transaction_agent(request: str):
    """For transaction related tasks like transaction summary, transaction download"""
    return transaction_agent.invoke({
        "user_input": request
    })


@tool
def call_general_services_agent(request: str):
    """For general banking services like open FD, cheque book order."""
    return general_services_agent.invoke({
        "user_input": request
    })




tools = [
    call_account_agent,
    call_transaction_agent,
    call_general_services_agent,
]

llm = ChatOllama(
    model="llama3.2",
    temperature=0
)

coordinator_llm = llm.bind_tools(tools)


def coordinator(state):

    messages = [
        {
            "role": "system",
            "content": """
            You are a coordinator agent.

            Choose the most appropriate specialized
            agent tool based on the user request.

            Do not perform the specialized task yourself.
            """
        },
        {
            "role": "user",
            "content": state["user_input"]
        }
    ]

    response = coordinator_llm.invoke(messages)

    return {"messages": [response]}


builder = StateGraph(MessagesState)

builder.add_node("coordinator", coordinator)
builder.add_node("agents", ToolNode(tools))

builder.add_edge(START, "coordinator")

builder.add_conditional_edges(
    "coordinator",
    tools_condition,
    {
        "tools": "agents",
        END: END
    }
)

builder.add_edge("agents", "coordinator")

app = builder.compile()