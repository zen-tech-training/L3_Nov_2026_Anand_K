
from langchain_core.messages.tool import ToolMessage
from langchain_core.messages import AIMessage
from langgraph.prebuilt import ToolNode
from app.graphs.state import BankingState
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from langchain.tools import tool
from langchain_ollama import ChatOllama
import os
from dotenv import load_dotenv
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain_core.output_parsers import StrOutputParser

model = ChatOllama(model="llama3.2")
enquiry_graph = None
retriever = None

def retrieve_documents_node(state: BankingState):
    print(f"retrieve_documents_node: {state['messages'][-1].content}")
    question = state['messages'][-1].content
    global retriever
    documents = retriever.invoke(question)
    return {
        "documents": documents
    }

def generate_answer_node(state: BankingState):
    question = state['messages'][-1].content
    documents = state['documents']

    context = "\n\n".join(
        document.page_content for document in documents
    )
    USER_PROMPT = ChatPromptTemplate.from_messages([
        ("system", "Answer ONLY from the provided context. If not found, say you don't know."),
        ("human", "Question: {question}\n\nContext:\n{context}")
    ])

    messages = USER_PROMPT.invoke({
        "context": context,
        "question": question
    })
    response = model.invoke(messages)
    return {"messages": [response], "execution_status": "COMPLETED"}


def setup_rag_pipeline():
    
    loader = TextLoader("./knowledge_base.txt")
    docs = loader.load()  # one Document per page
    
    splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=20)
    splits = splitter.split_documents(docs)

    emb = OllamaEmbeddings(model="nomic-embed-text")
    vs = FAISS.from_documents(splits, emb)
    global retriever
    retriever = vs.as_retriever(search_type="similarity", search_kwargs={"k": 4})

def build_enquires_graph(checkpointer):
    # Pre-RAG activity
    setup_rag_pipeline()

    enquiry_graph_builder = StateGraph(BankingState)

    # Node registration
    enquiry_graph_builder.add_node("retrieve_documents_node", retrieve_documents_node)
    enquiry_graph_builder.add_node("generate_answer_node", generate_answer_node)

    # Add edges to nodes
    enquiry_graph_builder.add_edge(START, "retrieve_documents_node")
    enquiry_graph_builder.add_edge("retrieve_documents_node", "generate_answer_node")
    enquiry_graph_builder.add_edge("generate_answer_node", END)

    global enquiry_graph
    enquiry_graph = enquiry_graph_builder.compile(checkpointer=checkpointer)
    return enquiry_graph

