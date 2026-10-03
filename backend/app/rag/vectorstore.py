from langchain_chroma import Chroma
from app.rag.embeddings import get_embeddings
from app.config import settings

_vectorstore = None

def get_vectorstore() -> Chroma:
    global _vectorstore
    if _vectorstore is None:
        embeddings = get_embeddings()
        _vectorstore = Chroma(
            collection_name="legal_authorities",
            embedding_function=embeddings,
            persist_directory=settings.CHROMADB_DIR
        )
    return _vectorstore
