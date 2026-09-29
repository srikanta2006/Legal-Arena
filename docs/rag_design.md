# RAG Pipeline Design - LegalArena

Retrieval-Augmented Generation (RAG) is central to ensuring grounded legal arguments.

## Architecture
- **Ingestion**: Documents are parsed, cleaned, chunked, and enriched with metadata (e.g., citation, section, court).
- **Embedding**: Configurable embedding models transform legal text into vector representations.
- **Storage**: ChromaDB is used as the vector database for storing and querying embeddings.
- **Retrieval**: Independent retrieval interfaces allow Prosecution and Defence to query authorities without exposing their search strategies to each other.
