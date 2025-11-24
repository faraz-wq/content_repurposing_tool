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
RETRIEVAL_K = 5  # Number of chunks to retrieve

# --- LLM CONFIGURATION ---
TEMPLATE_SELECTION_TEMPERATURE = 0.3  # Lower for more deterministic selection
CONTENT_GENERATION_TEMPERATURE = 0.7  # Higher for more creative content
