"""
Document Processing Agent

This agent is responsible for:
- Loading PDF documents
- Chunking text into manageable pieces
- Creating embeddings
- Storing in ChromaDB vector database
"""

import os
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..models import WorkflowState
from ..config import (
    EMBEDDING_MODEL_NAME,
    PDF_FILE,
    DB_PATH,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
)


def document_processing_agent(state: WorkflowState) -> WorkflowState:
    """
    Agent responsible for loading PDFs, chunking, and storing in ChromaDB.
    This agent ensures the vector database is ready for retrieval.
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated workflow state with vector_db_ready flag set
    """
    print("🔄 [Document Processing Agent] Initializing vector database...")
    
    try:
        if not os.path.exists(DB_PATH):
            print(f"📄 Loading {PDF_FILE}...")
            if not os.path.exists(PDF_FILE):
                state["error"] = f"Error: {PDF_FILE} not found!"
                state["vector_db_ready"] = False
                return state

            # Load PDF
            loader = PyPDFLoader(PDF_FILE)
            raw_docs = loader.load()
            
            # Chunk documents
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=CHUNK_SIZE, 
                chunk_overlap=CHUNK_OVERLAP
            )
            chunks = text_splitter.split_documents(raw_docs)
            
            print(f"✂️  Created {len(chunks)} chunks from document")
            
            # Initialize embeddings
            embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
            
            # Create vector database
            print("💾 Creating Vector Database...")
            vector_db = Chroma.from_documents(
                documents=chunks, 
                embedding=embedding_model,
                persist_directory=DB_PATH
            )
            print("✅ Database created and saved!")
        else:
            print("✅ Vector database already exists, loading from disk...")
        
        state["vector_db_ready"] = True
        
    except Exception as e:
        state["error"] = f"Document processing error: {str(e)}"
        state["vector_db_ready"] = False
    
    return state
