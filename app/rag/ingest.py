"""
Run this once to load documents into ChromaDB:
    python -m app.rag.ingest

Place .txt files in the data/ directory before running.
"""
import uuid
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

CHROMA_PATH = "./chroma_db"
DATA_PATH = "./data"
CHUNK_SIZE = 500

_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)


def ingest_documents():
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        name="documents",
        embedding_function=_embedding_fn,
    )

    data_path = Path(DATA_PATH)
    if not data_path.exists():
        print(f"[ingest] data/ directory not found at {DATA_PATH}")
        return

    documents, metadatas, ids = [], [], []

    for file_path in data_path.glob("*.txt"):
        text = file_path.read_text(encoding="utf-8")
        chunks = [text[i : i + CHUNK_SIZE] for i in range(0, len(text), CHUNK_SIZE)]
        for chunk in chunks:
            if chunk.strip():
                documents.append(chunk)
                metadatas.append({"source": file_path.name})
                ids.append(str(uuid.uuid4()))

    if not documents:
        print("[ingest] No .txt files found in data/")
        return

    collection.add(documents=documents, metadatas=metadatas, ids=ids)
    print(f"[ingest] Added {len(documents)} chunks from {len(list(data_path.glob('*.txt')))} files")


if __name__ == "__main__":
    ingest_documents()
