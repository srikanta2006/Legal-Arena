from langchain_core.embeddings import Embeddings
from app.config import settings
import chromadb.utils.embedding_functions as ef

class LocalChromaEmbeddings(Embeddings):
    """
    Local embedding generator using Chroma's built-in all-MiniLM-L6-v2 ONNX model.
    Runs 100% locally on CPU/GPU without requiring external API credits.
    """
    def __init__(self):
        self.fn = ef.DefaultEmbeddingFunction()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.fn(texts)

    def embed_query(self, text: str) -> list[float]:
        return self.fn([text])[0]

def get_embeddings():
    # If explicitly openai and not a groq key, use OpenAIEmbeddings
    if settings.EMBEDDING_PROVIDER == "openai" and settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("gsk_"):
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY,
            base_url="https://api.openai.com/v1", max_retries=0,
            timeout=settings.PROVIDER_TIMEOUT_SECONDS
        )
    # Default to local free embeddings
    return LocalChromaEmbeddings()
