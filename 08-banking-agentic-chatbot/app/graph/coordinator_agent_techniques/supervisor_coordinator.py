# Below code is a pseudo code of supervisor  agent technique for coordinator agents.
# You need to make necessary changes to use the code for your application.

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOllama
from pydantic import BaseModel

class SupervisorState(TypedDict):
    user_input: str
    account_result: str
    transaction_result: str
    report_result: str
    next_agent: str
    final_response: str


class NextStep(BaseModel):
    next_agent: Literal[
        "account",
        "transaction",
        "document",
        "finish"
    ]


llm = ChatOllama(model="llama3.2", temperature=0)

supervisor_llm = llm.with_structured_output(NextStep)


def supervisor(state):

    decision = supervisor_llm.invoke(f"""
    You are a supervisor managing specialized agents.

    User request:
    {state['user_input']}

    Account result:
    {state.get('account_result', '')}

    Transaction result:
    {state.get('transaction_result', '')}

    Decide which agent should execute next.

    Choose finish if the task is complete.
    """)

    return {"next_agent": decision.next_agent}


def account_node(state):
    result = account_agent.invoke({
        "user_input": state["user_input"]
    })
    return {"account_result": result["response"]}


def transaction_node(state):
    result = transaction_agent.invoke({
        "user_input": state["user_input"]
    })
    return {"transaction_result": result["response"]}


def document_node(state):
    result = document_app.invoke({
        "user_input": state["user_input"],
        "account_result": state["account_result"],
        "transaction_result": state["transaction_result"]
    })
    return {"report_result": result["response"]}


def finish_node(state):
    return {
        "final_response": state.get("account_result")
        or state.get("account_result")
        or state.get("transaction_result")
        or "Task completed."
    }


def route_supervisor(state):
    return state["next_agent"]


builder = StateGraph(SupervisorState)

builder.add_node("supervisor", supervisor)
builder.add_node("account", account_node)
builder.add_node("transaction", transaction_node)
builder.add_node("document", document_node)
builder.add_node("finish", finish_node)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "account": "account",
        "transaction": "transaction",
        "document": "document",
        "finish": "finish"
    }
)

for node in ["account", "sql", "document"]:
    builder.add_edge(node, "supervisor")

builder.add_edge("finish", END)

app = builder.compile()

