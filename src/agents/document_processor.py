"""
Document Processing Agent (User Content Version)

This agent is responsible for:
- Processing user-provided content (already extracted text)
- Chunking text into manageable pieces
- Creating embeddings
- Storing in temporary ChromaDB for this session
"""

import os
import uuid
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from ..models import WorkflowState
from ..config import (
    EMBEDDING_MODEL_NAME,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
)

# Global storage for vector databases (keyed by thread_id)
# This is necessary because TypedDict doesn't support arbitrary objects
_vector_db_storage = {}


def document_processing_agent(state: WorkflowState) -> WorkflowState:
    """
    Agent responsible for processing user-provided content and storing in ChromaDB.
    Creates a temporary vector database for each request.
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated workflow state with vector_db_ready flag set
    """
    print("🔄 [Document Processing Agent] Processing user content...")
    
    try:
        # Check if source content is provided
        if not state.get("source_content"):
            state["error"] = "No source content provided"
            state["vector_db_ready"] = False
            return state
        
        source_content = state["source_content"]
        
        # Create document from source content
        doc = Document(
            page_content=source_content,
            metadata={"source": "user_provided", "type": "text"}
        )
        
        # Chunk the document
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP
        )
        chunks = text_splitter.split_documents([doc])
        
        print(f"✂️  Created {len(chunks)} chunks from user content")
        
        # Initialize embeddings
        embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
        
        # Create temporary vector database (in-memory, no persistence)
        # Each request gets its own isolated vector store
        collection_id = f"temp_{uuid.uuid4().hex[:8]}"
        print(f"💾 Creating temporary vector database ({collection_id})...")
        
        vector_db = Chroma.from_documents(
            documents=chunks,
            embedding=embedding_model,
            collection_name=collection_id
        )
        
        # Store the vector_db in global storage with a unique key
        # We'll use the collection_id as the key
        _vector_db_storage[collection_id] = vector_db
        
        # Store the collection_id in state so content generator can retrieve it
        state["_db_collection_id"] = collection_id
        state["vector_db_ready"] = True
        
        print("✅ Vector database created successfully!")
        
    except Exception as e:
        state["error"] = f"Document processing error: {str(e)}"
        state["vector_db_ready"] = False
        print(f"❌ Error: {e}")
    
    return state


def cleanup_vector_db(collection_id: str):
    """Clean up vector database from storage"""
    if collection_id in _vector_db_storage:
        del _vector_db_storage[collection_id]


def get_vector_db(collection_id: str):
    """Retrieve vector database from storage"""
    return _vector_db_storage.get(collection_id)
