"""
rag_ingest.py - Selective, idempotent documentation ingestion for React documentation.

Key Features:
- Targets official documentation under knowledge_base/react.dev/src/content
- Skips non-documentation assets: CONTRIBUTING, CODE_OF_CONDUCT, LICENSE, .claude, etc.
- Injects metadata: `domain="frontend"`, `source=<relative_path>`.
- Fully idempotent: deterministic chunk IDs (SHA-256) and collection reset support.
- Aligns embeddings with ChromaDB collection dimensionality (3072-d Gemini or 384-d HuggingFace).
"""

import glob
import hashlib
import os
import sqlite3
import time

from dotenv import find_dotenv, load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv(find_dotenv())

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KNOWLEDGE_BASE_DIR = os.path.join(BASE_DIR, "knowledge_base", "react.dev")
CHROMA_DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "chroma_db"))

FRONTEND_CURATED_DIR = os.path.join(BASE_DIR, "knowledge_base", "frontend")

ALLOWED_SUBDIRS = [
    os.path.join(KNOWLEDGE_BASE_DIR, "src", "content"),
    FRONTEND_CURATED_DIR,
]

SKIP_PATTERNS = [
    "contributing",
    "code_of_conduct",
    "license",
    ".claude",
    ".github",
    ".husky",
    "__tests__",
    "pull_request_template",
    "package.json",
    "yarn.lock",
]


def should_skip_path(path: str) -> bool:
    """Checks if a file path should be excluded from ingestion."""
    norm = path.replace("\\", "/").lower()
    return any(pattern in norm for pattern in SKIP_PATTERNS)


def get_deterministic_id(source_path: str, chunk_index: int) -> str:
    """Generates a stable, reproducible SHA-256 identifier for a document chunk."""
    seed = f"frontend:{source_path}:{chunk_index}".encode()
    return hashlib.sha256(seed).hexdigest()


def _get_chroma_dimension(db_dir: str) -> int | None:
    sqlite_path = os.path.join(db_dir, "chroma.sqlite3")
    if not os.path.exists(sqlite_path):
        return None
    try:
        conn = sqlite3.connect(sqlite_path)
        row = conn.execute(
            "SELECT dimension FROM collections WHERE name='langchain' LIMIT 1"
        ).fetchone()
        conn.close()
        return int(row[0]) if row and row[0] is not None else None
    except Exception:
        return None


class _ChromaONNXEmbeddings:
    """Lightweight 384-d embedding wrapper over Chroma's built-in ONNX all-MiniLM-L6-v2."""

    def __init__(self):
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self._ef = DefaultEmbeddingFunction()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, vec)) for vec in self._ef(texts)]

    def embed_query(self, text: str) -> list[float]:
        return list(map(float, self._ef([text])[0]))


def _get_embeddings_and_chroma():
    try:
        from langchain_chroma import Chroma
    except ImportError:
        from langchain_community.vectorstores import Chroma

    provider = os.getenv("EMBEDDING_PROVIDER", "").lower().strip()
    existing_dim = _get_chroma_dimension(CHROMA_DB_DIR)
    use_gemini = provider == "gemini" or existing_dim == 3072

    if use_gemini:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        print("Initializing Google Gemini embeddings (models/gemini-embedding-001, 3072-d)...", flush=True)
        return GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001"), Chroma, True

    try:
        from langchain_huggingface import HuggingFaceEmbeddings

        print("Initializing local HuggingFace embeddings (all-MiniLM-L6-v2, 384-d)...", flush=True)
        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2"), Chroma, False
    except ImportError:
        print("Initializing local Chroma ONNX embeddings (all-MiniLM-L6-v2, 384-d)...", flush=True)
        return _ChromaONNXEmbeddings(), Chroma, False


def ingest_docs(reset_collection: bool = False):
    """
    Scans React documentation files, splits into chunks with domain='frontend',
    and writes to ChromaDB with deterministic IDs for idempotent upsert.
    """
    print(f"Scanning documentation directories in: {KNOWLEDGE_BASE_DIR}", flush=True)
    all_files = []

    for target_dir in ALLOWED_SUBDIRS:
        if not os.path.exists(target_dir):
            print(f"Directory not found, skipping: {target_dir}", flush=True)
            continue

        for ext in ("**/*.md", "**/*.mdx"):
            matched = glob.glob(os.path.join(target_dir, ext), recursive=True)
            for file_path in matched:
                if not should_skip_path(file_path):
                    all_files.append(file_path)

    all_files = sorted(set(all_files))
    if not all_files:
        print("No matching documentation files found.", flush=True)
        return

    print(f"Found {len(all_files)} React documentation files for frontend ingestion.", flush=True)

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    all_chunks = []
    deterministic_ids = []

    for file_path in all_files:
        try:
            rel_path = os.path.relpath(file_path, KNOWLEDGE_BASE_DIR).replace("\\", "/")
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            docs = [
                Document(
                    page_content=content,
                    metadata={"source": rel_path, "domain": "frontend"},
                )
            ]

            chunks = text_splitter.split_documents(docs)
            for idx, chunk in enumerate(chunks):
                chunk.metadata["domain"] = "frontend"
                chunk.metadata["source"] = rel_path
                chunk.metadata["chunk_index"] = idx
                cid = get_deterministic_id(rel_path, idx)
                all_chunks.append(chunk)
                deterministic_ids.append(cid)

        except Exception as e:
            print(f"Error processing {file_path}: {e}", flush=True)

    if not all_chunks:
        print("No content chunks could be extracted. Aborting.", flush=True)
        return

    print(f"Extracted {len(all_chunks)} total chunks.", flush=True)
    embeddings, chroma_cls, is_remote_api = _get_embeddings_and_chroma()

    print(f"Connecting to ChromaDB at {CHROMA_DB_DIR}...", flush=True)
    vectorstore = chroma_cls(
        persist_directory=CHROMA_DB_DIR,
        embedding_function=embeddings,
        collection_name="langchain",
    )

    if reset_collection:
        print("Reset collection requested. Clearing existing frontend chunks...", flush=True)
        try:
            vectorstore.delete(where={"domain": "frontend"})
            print("Cleared existing frontend documents from collection.", flush=True)
        except Exception as err:
            print(f"Collection reset warning: {err}", flush=True)
    else:
        try:
            existing_ids = set(vectorstore._collection.get(include=[])["ids"])
            if existing_ids:
                filtered_docs = []
                filtered_ids = []
                for doc, cid in zip(all_chunks, deterministic_ids):
                    if cid not in existing_ids:
                        filtered_docs.append(doc)
                        filtered_ids.append(cid)
                skipped = len(all_chunks) - len(filtered_docs)
                if skipped > 0:
                    print(
                        f"Resuming idempotently: skipping {skipped} already-indexed chunk(s); {len(filtered_docs)} remaining.",
                        flush=True,
                    )
                all_chunks = filtered_docs
                deterministic_ids = filtered_ids
        except Exception as err:
            print(f"Existing ID lookup notice: {err}", flush=True)

    if not all_chunks:
        print(">>> SUCCESS: All React documentation chunks are already indexed in ChromaDB! <<<", flush=True)
        return

    batch_size = 60 if is_remote_api else 200
    total_batches = (len(all_chunks) - 1) // batch_size + 1
    print(
        f"Writing {len(all_chunks)} chunks across {total_batches} batch(es) with deterministic IDs...",
        flush=True,
    )

    for i in range(0, len(all_chunks), batch_size):
        batch_num = i // batch_size + 1
        batch_docs = all_chunks[i : i + batch_size]
        batch_ids = deterministic_ids[i : i + batch_size]
        print(
            f"Adding batch {batch_num}/{total_batches} ({len(batch_docs)} chunks)...",
            flush=True,
        )

        for attempt in range(8):
            try:
                vectorstore.add_documents(documents=batch_docs, ids=batch_ids)
                break
            except Exception as err:
                err_str = str(err).lower()
                if attempt < 7 and (
                    "429" in err_str
                    or "rate" in err_str
                    or "quota" in err_str
                    or "resource_exhausted" in err_str
                ):
                    wait_s = min(65, 15 + 15 * attempt)
                    print(
                        f"Embedding rate limit hit on batch {batch_num}; waiting {wait_s}s...",
                        flush=True,
                    )
                    time.sleep(wait_s)
                else:
                    raise

        if is_remote_api and batch_num < total_batches:
            time.sleep(2.0)

    print(
        f">>> SUCCESS: Ingested {len(all_chunks)} chunks from {len(all_files)} React docs idempotently! <<<",
        flush=True,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ingest React documentation into ChromaDB")
    parser.add_argument(
        "--reset", action="store_true", help="Reset existing frontend chunks in collection"
    )
    args = parser.parse_args()
    ingest_docs(reset_collection=args.reset)
