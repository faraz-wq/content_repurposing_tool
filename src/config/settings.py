"""
Content Repurposing Engine - Configuration Settings

This module contains all configuration settings and constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# --- MODEL CONFIGURATION ---
MODEL_NAME = os.getenv("OPENROUTER_MODEL")
if not MODEL_NAME:
    raise ValueError("OPENROUTER_MODEL environment variable is not set. Please set it in your .env file.")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY environment variable is not set. Please set it in your .env file.")

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# --- EMBEDDING CONFIGURATION ---
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# --- FILE PATHS ---
PDF_FILE = "data/pdfs/impact-report-2024-25-text-only-accessible-document.pdf"
DB_PATH = "storage/chroma_db"

# --- CHUNKING CONFIGURATION ---
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100

# --- RETRIEVAL CONFIGURATION ---
RETRIEVAL_K = 10  # Default number of chunks to retrieve

# Dynamic retrieval settings based on content type
RETRIEVAL_K_BY_TYPE = {
    "linkedin_post": 5,       # Short posts need less context
    "linkedin_article": 15,   # Long articles need more comprehensive context
    "twitter_thread": 8,      # Medium context for threads
    "email_chain": 10,        # Balanced context for email sequences
}

def get_retrieval_k(content_type: str = None, custom_k: int = None) -> int:
    """
    Determine the number of chunks to retrieve dynamically.

    Args:
        content_type: Type of content being generated
        custom_k: User-specified override value

    Returns:
        Number of chunks to retrieve
    """
    if custom_k is not None and custom_k > 0:
        return custom_k

    if content_type and content_type in RETRIEVAL_K_BY_TYPE:
        return RETRIEVAL_K_BY_TYPE[content_type]

    return RETRIEVAL_K

# --- LLM CONFIGURATION ---
TEMPLATE_SELECTION_TEMPERATURE = 0.3  # Lower for more deterministic selection
CONTENT_GENERATION_TEMPERATURE = 0.4  # Higher for more creative content
