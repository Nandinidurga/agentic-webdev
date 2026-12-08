import os
from langchain_community.vectorstores import Chroma


def knowledge_node(state):
    print("--- RAG KNOWLEDGE AGENT (FULL-STACK DUAL RETRIEVAL) ---", flush=True)
    prompt = state.get("prompt", "")
    plan = state.get("plan", "")[:600]

    db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "chroma_db"))
    context = ""

    if os.path.exists(db_path):
        try:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
            vectorstore = Chroma(persist_directory=db_path, embedding_function=embeddings)

            # 1. Backend architecture retrieval (filtered by domain when available)
            backend_query = (
                f"Express Node.js multi-entity REST API routes analytics middleware error handling {prompt} {plan}"
            )
            try:
                backend_docs = vectorstore.similarity_search(
                    backend_query, k=2, filter={"domain": "backend"}
                )
            except Exception:
                backend_docs = []
            if not backend_docs:
                backend_docs = vectorstore.as_retriever(search_kwargs={"k": 2}).invoke(backend_query)

            # 2. Frontend UI architecture retrieval (filtered by domain when available)
            frontend_query = (
                f"React modular multi-component UI Sidebar Dashboard Tailwind layout state hooks {prompt} {plan}"
            )
            try:
                frontend_docs = vectorstore.similarity_search(
                    frontend_query, k=2, filter={"domain": "frontend"}
                )
            except Exception:
                frontend_docs = []
            if not frontend_docs:
                frontend_docs = vectorstore.as_retriever(search_kwargs={"k": 2}).invoke(frontend_query)

            backend_context = "\n---\n".join(
                [
                    f"[Source: {doc.metadata.get('source', 'backend')}]:\n{doc.page_content}"
                    for doc in backend_docs
                ]
            )
            frontend_context = "\n---\n".join(
                [
                    f"[Source: {doc.metadata.get('source', 'frontend')}]:\n{doc.page_content}"
                    for doc in frontend_docs
                ]
            )

            context = (
                "=== BACKEND REFERENCE DOCUMENTATION (RAG) ===\n"
                f"{backend_context}\n\n"
                "=== FRONTEND REFERENCE DOCUMENTATION (RAG) ===\n"
                f"{frontend_context}"
            )

            print(
                f"Retrieved {len(backend_docs)} backend doc chunks and {len(frontend_docs)} frontend doc chunks from ChromaDB.",
                flush=True,
            )
        except Exception as e:
            print(f"Error querying ChromaDB: {e}", flush=True)
            context = "RAG context query failed. Rely on base training."
    else:
        context = "No RAG DB found. Rely on base training."

    return {"context": context}
