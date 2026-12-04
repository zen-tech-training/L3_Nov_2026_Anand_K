
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, SystemMessage
import json
from contextlib import asynccontextmanager
from langgraph.checkpoint.memory import InMemorySaver
from app.graph.workflow import build_banking_graph
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command

# Initialize these during application lifespan.
banking_graph = None

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Initializing LangGraph agent...")

    # Initialize graph only once
    checkpoint = InMemorySaver()
    global banking_graph
    banking_graph = await build_banking_graph(checkpoint)

    print("LangGraph agent initialized successfully!")

    yield

    # Cleanup when server shuts down
    print("Shutting down FastAPI...")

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
async def chatbot(request: ApprovalRequest):

    print(f'/approval called - request: {request}')

    config = {
        "configurable": {
            "thread_id": "tom_thread"
        }
    }

    if(request.approved == True):
        command = Command(resume="approve")
    else:
        command = Command(resume="deny")
    approved_response = await banking_graph.ainvoke(command, config=config)


    return { "status": "success" }

@app.post("/chatbot")
async def chatbot(request: ChatRequest):

    print(f'/chatbot called - request: {request}')

    config = {
        "configurable": {
            "thread_id": "tom_thread"
        }
    }

    state = {
        "messages": [
            SystemMessage(
                content=f"""
                    You are a helpful customer support assistant.
                    The current customer ID is: {request.user_context["customer_id"]}.
                    Use this customer ID when answering customer-related questions.
                    Do not ask the user for their customer ID.
                """
            ),
            HumanMessage(content=request.message)
        ],
        #"customer_id": request.user_context["customer_id"],
        #"session_id": request.user_context["user_id"]
    }

    result = await banking_graph.ainvoke({
        "messages": state['messages'],
                    # [{"role": "user", "content": state['messages'][0]}],
                    "customer_id": request.user_context["customer_id"],
                    "session_id": request.user_context["user_id"]
    }, config=config
    )
    print(f'/chatbot result: {result}')
    #return {"response": result['messages'][-1].content, "execution_status": result.get("execution_status", "UNKNOWN")}

    if 'response' in result:
        print('response is found')
        return {"response": result['messages'][-1].content, "execution_status": result.get('execution_status', "UNKNOWN")}
        #return {"response": result['response'], "execution_status": result.get('execution_status', "UNKNOWN")}
    elif '__interrupt__' in result:
        print('__interrupt__ is found', result['__interrupt__'])
        return {
            "status": "PENDING_APPROVAL",
            "thread_id": request.user_context["user_id"],
            "interrupt_data": {
                "type": result['__interrupt__'][0].value['tool'],
                "message": result['__interrupt__'][0].value['question'],
            }
        }
    else:
        print('response is not found')
        return {"response": result['messages'][-1].content, "execution_status": result.get('execution_status', "UNKNOWN")}

    

# py -m uvicorn app.main:app --reload --port 9000
