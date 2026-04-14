import chromadb
from chromadb.utils import embedding_functions
from langsmith import traceable

CHROMA_PATH = "./chroma_db"

_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

_client = chromadb.PersistentClient(path=CHROMA_PATH)


def _get_collection():
    return _client.get_or_create_collection(
        name="documents",
        embedding_function=_embedding_fn,
    )


class _Doc:
    def __init__(self, page_content: str, metadata: dict):
        self.page_content = page_content
        self.metadata = metadata


@traceable(name="rag-retrieve", run_type="retriever")
def retrieve_context(query: str, k: int = 3) -> list[_Doc]:
    collection = _get_collection()
    count = collection.count()
    if count == 0:
        return []

    results = collection.query(query_texts=[query], n_results=min(k, count))
    docs = []
    if results["documents"]:
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            docs.append(_Doc(page_content=doc, metadata=meta))
    return docs
