from langchain_ollama import OllamaEmbeddings
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS



agents = [
    {
        "name": "coding",
        "description": "Programming, Python, Java, debugging and software development."
    },
    {
        "name": "sql",
        "description": "SQL queries, database management and data analytics."
    },
    {
        "name": "research",
        "description": "Web research, competitor analysis and information gathering."
    },
    {
        "name": "document",
        "description": "PDF, Word, Excel processing and document summarization."
    }
]

embeddings = OllamaEmbeddings(
    model="nomic-embed-text"
)

documents = [
    Document(
        page_content=agent["description"],
        metadata={"agent": agent["name"]}
    )
    for agent in agents
]

vector_store = FAISS.from_documents(
    documents,
    embeddings
)

def semantic_coordinator(state):

    prompt = state["user_input"]

    results = vector_store.similarity_search_with_score(
        prompt,
        k=1
    )

    document, score = results[0]

    return {
        "selected_agent": document.metadata["agent"],
        "similarity_score": float(score)
    }