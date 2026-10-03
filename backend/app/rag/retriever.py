from typing import List, Optional, Dict, Any
from app.rag.vectorstore import get_vectorstore
from app.config import settings
from langchain_core.documents import Document

def retrieve(query: str, filters: Optional[Dict[str, Any]] = None, top_k: int = -1) -> List[Document]:
    if top_k == -1:
        top_k = settings.RETRIEVER_TOP_K
    
    vectorstore = get_vectorstore()
    
    # We use vectorstore.similarity_search
    results = vectorstore.similarity_search(
        query=query,
        k=top_k,
        filter=filters
    )
    return results
