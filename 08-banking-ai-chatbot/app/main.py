
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, SystemMessage
import json
from contextlib import asynccontextmanager
from app.graphs.workflow import build_banking_graph
from langgraph.checkpoint.memory import MemorySaver
from fastapi.middleware.cors import CORSMiddleware

banking_graph = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing the banking graph...")
    checkpointer = MemorySaver()
    global banking_graph
    banking_graph = build_banking_graph(checkpointer=checkpointer)
    
    print("Banking graph initialized.")

    yield

    print("Cleaning up resources...")

app = FastAPI(title="Banking Chatbot Application", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str
    user_context: dict

class ApprovalRequest(BaseModel):
    approved: bool
    user_context: dict

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # or ["*"] for all origins
    allow_credentials=True,
    allow_methods=["*"],            # or ["GET", "POST", ...]
    allow_headers=["*"],            # or specific headers
)

@app.post("/approval")
async def approval(request: ApprovalRequest):

    print(f'/approval called - request: {request}')

    return{"status": "success"}

@app.post("/chatbot")
async def chatbot(request: ChatRequest):

    print(f'/chatbot called - request: {request}')

    config = {
        "configurable": {
            "thread_id": request.user_context["user_id"],
            "user_id": request.user_context["user_id"],
        }
    }

    state = {
        "messages": [
            SystemMessage(
                content=f""""
                You are a helpful customer support assistant for a banking application.
                The current customer ID is {request.user_context["customer_id"]}.
                Use this customer ID when answering customer related questions.
                Don't ask user for their customer ID, as it is already provided in the context.
                """
            ),
            HumanMessage(content=request.message)
        ]
    }

    result = await banking_graph.ainvoke( {
            "messages": state["messages"]
        }, config=config
    )
    print(f'/chatbot called - result: {result}')
    #print(f'result.response {result['response']}')
    if 'response' in result: # fallback node
        return {"response": result['response'], "execution_status": result.get('execution_status', "UNKNOWN")}
    elif '__interrupt__' in result: # withdraw node
        return {
            "status": "PENDING_APPROVAL",
            "thread_id": request.user_context["user_id"],
            "interrupt_data": {
                "type": result['__interrupt__'][0].value['tool'], # type=withdraw
                "message": result['__interrupt__'][0].value['question'] #message=Shall I withdraw the amount from your account?
            }
        }
    else: # all remaining nodes
        return {"response": result['messages'][-1].content, "execution_status": result.get('execution_status', "UNKNOWN")}
    



# py -m uvicorn app.main:app --reload --port 9000
