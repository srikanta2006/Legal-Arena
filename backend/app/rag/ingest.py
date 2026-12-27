from typing import List, Dict, Any
import uuid
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.rag.vectorstore import get_vectorstore
from app.config import settings

def split_documents(documents: List[Dict[str, Any]]) -> list[Document]:
    """
    Ingest a list of documents into ChromaDB.
    Expected format for each document:
    {
        "text": "The full text of the document...",
        "metadata": {
            "case_name": "...",
            "citation": "...",
            "document_id": "...",
            # ... other metadata
        }
    }
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP
    )
    
    docs_to_embed = []
    
    for doc in documents:
        text = doc.get("text", "")
        metadata = dict(doc.get("metadata", {}))
        
        # Ensure document_id is present
        if "document_id" not in metadata:
            metadata["document_id"] = str(uuid.uuid4())
            
        chunks = text_splitter.split_text(text)
        
        for index, chunk in enumerate(chunks):
            chunk_id = f"{metadata['document_id']}:chunk:{index}"
            docs_to_embed.append(
                Document(
                    page_content=chunk,
                    metadata={**metadata, "chunk_id": chunk_id, "chunk_index": index}
                )
            )
            
    return docs_to_embed


def ingest_documents(documents: List[Dict[str, Any]]):
    docs_to_embed = split_documents(documents)
    if docs_to_embed:
        vectorstore = get_vectorstore()
        vectorstore.add_documents(docs_to_embed, ids=[d.metadata["chunk_id"] for d in docs_to_embed])
        
    return len(docs_to_embed)
