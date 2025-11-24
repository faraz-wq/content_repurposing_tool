"""
Content Repurposing Engine - State Models

This module defines the state schema used throughout the LangGraph workflow.
"""

from typing import TypedDict


class WorkflowState(TypedDict):
    """
    State that flows through the entire workflow.
    
    Attributes:
        query: User's input query/topic
        content_type: Selected content template type (linkedin_post, twitter_thread, etc.)
        vector_db_ready: Flag indicating if ChromaDB is initialized and ready
        retrieved_context: Combined text from retrieved document chunks
        generated_content: Final generated content from the LLM
        source_documents: List of source documents used for generation
        error: Error message if any step fails
    """
    query: str
    content_type: str | None
    vector_db_ready: bool
    retrieved_context: str | None
    generated_content: str | None
    source_documents: list | None
    error: str | None
