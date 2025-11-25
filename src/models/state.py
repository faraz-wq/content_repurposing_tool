"""
Content Repurposing Engine - State Models

This module defines the state schema used throughout the LangGraph workflow.
"""

from typing import TypedDict


class WorkflowState(TypedDict, total=False):
    """
    State that flows through the entire workflow.
    
    Attributes:
        query: User's input query/topic
        source_content: User-provided source content (text from file or direct input)
        content_type: Selected content template type (linkedin_post, twitter_thread, etc.)
        vector_db_ready: Flag indicating if ChromaDB is initialized and ready
        retrieved_context: Combined text from retrieved document chunks
        generated_content: Final generated content from the LLM
        source_documents: List of source documents used for generation
        error: Error message if any step fails
        _db_collection_id: Internal field for vector database collection ID
    """
    query: str
    source_content: str | None
    content_type: str | None
    vector_db_ready: bool
    retrieved_context: str | None
    generated_content: str | None
    source_documents: list | None
    error: str | None
    _db_collection_id: str | None  # Internal field for vector DB storage

