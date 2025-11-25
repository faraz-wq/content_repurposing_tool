"""
Content Repurposing Engine - FastAPI Application

A scalable REST API for content repurposing using LangGraph multi-agent workflow.
Designed for multi-user scenarios with stateless operation and context management.
"""

import os
import io
import uuid
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from src.workflow import create_workflow
from src.config import PROMPT_TEMPLATES
from src.api.models import (
    ContentGenerationRequest,
    ContentGenerationResponse,
    SourceDocument,
    HealthResponse,
    ErrorResponse,
)
from src.utils import extract_text_from_file


# Global workflow instance (shared across requests for efficiency)
workflow_app = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    Initializes the workflow once at startup for efficiency.
    """
    global workflow_app
    
    print("🚀 Initializing Content Repurposing Engine API...")
    
    # Initialize workflow once at startup
    try:
        workflow_app = create_workflow()
        print("✅ Workflow initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize workflow: {e}")
        raise
    
    yield
    
    # Cleanup on shutdown
    print("🛑 Shutting down Content Repurposing Engine API...")
    workflow_app = None


# Create FastAPI app
app = FastAPI(
    title="Content Repurposing Engine API",
    description="AI-powered content repurposing using LangGraph multi-agent workflow",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse, tags=["Root"])
async def root():
    """Serve the web UI"""
    try:
        with open("static/index.html", "r") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return JSONResponse(
            status_code=404,
            content={"detail": "Web UI not found. Please ensure static/index.html exists."}
        )


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Health check endpoint to verify service status and dependencies.
    """
    return HealthResponse(
        status="healthy" if workflow_app else "degraded",
        vector_db_ready=True,  # Always true since we use user-provided content
        available_templates=list(PROMPT_TEMPLATES.keys()),
    )


@app.get("/api/v1/templates", tags=["Templates"])
async def get_templates():
    """
    Get list of available content templates.
    """
    return {
        "templates": list(PROMPT_TEMPLATES.keys()),
        "count": len(PROMPT_TEMPLATES),
    }


@app.post(
    "/api/v1/generate",
    response_model=ContentGenerationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse, "description": "Bad Request"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    },
    tags=["Content Generation"],
)
async def generate_content(request: ContentGenerationRequest):
    """
    Generate content based on the provided query and content type.
    
    - **query**: The topic or query to generate content for (required)
    - **content_type**: Type of content to generate (optional, AI will auto-select if not provided)
    
    Available content types:
    - linkedin_post: Short, engaging posts (150 words max)
    - linkedin_article: Long-form professional articles (800-1000 words)
    - twitter_thread: Viral thread format (max 10 tweets)
    - email_chain: 3-part email nurture sequence
    """
    
    if not workflow_app:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Workflow not initialized. Please try again later."
        )
    
    # Validate content_type if provided
    if request.content_type and request.content_type not in PROMPT_TEMPLATES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content_type. Must be one of: {list(PROMPT_TEMPLATES.keys())}"
        )
    
    # Create a unique thread ID for this request (stateless operation)
    # Each request gets its own isolated execution context
    thread_id = f"request-{uuid.uuid4()}"
    
    # Validate that source_content is provided
    if not request.source_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="source_content is required. Please provide text content or use the /api/v1/generate-from-file endpoint to upload a file."
        )
    
    # Initialize fresh state for this request (no context carryover)
    initial_state = {
        "query": request.query,
        "source_content": request.source_content,
        "content_type": request.content_type,
        "vector_db_ready": False,
        "retrieved_context": None,
        "generated_content": None,
        "source_documents": None,
        "error": None,
    }
    
    try:
        # Execute workflow with isolated thread ID
        config = {"configurable": {"thread_id": thread_id}}
        final_state = workflow_app.invoke(initial_state, config)
        
        # Check for errors
        if final_state.get("error"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=final_state["error"]
            )
        
        # Check if content was generated
        if not final_state.get("generated_content"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Content generation failed without error message"
            )
        
        # Format source documents
        sources = []
        if final_state.get("source_documents"):
            for doc in final_state["source_documents"]:
                sources.append(
                    SourceDocument(
                        source=os.path.basename(doc.metadata.get("source", "Unknown")),
                        page=doc.metadata.get("page", 0),
                        content_preview=doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
                    )
                )
        
        # Return successful response
        return ContentGenerationResponse(
            success=True,
            content_type=final_state["content_type"],
            generated_content=final_state["generated_content"],
            sources=sources,
            error=None,
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Catch any unexpected errors
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during content generation: {str(e)}"
        )


@app.post(
    "/api/v1/generate-from-file",
    response_model=ContentGenerationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse, "description": "Bad Request"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    },
    tags=["Content Generation"],
)
async def generate_content_from_file(
    file: UploadFile = File(..., description="Source file (PDF, DOCX, or TXT)"),
    query: str = Form(..., description="The topic or query to generate content for"),
    content_type: str = Form(None, description="Type of content to generate (optional)"),
):
    """
    Generate content from an uploaded file.
    
    - **file**: Upload a PDF, DOCX, or TXT file containing source content
    - **query**: The topic or query to generate content for
    - **content_type**: Type of content to generate (optional, AI will auto-select if not provided)
    
    Supported file formats:
    - PDF (.pdf)
    - Microsoft Word (.docx)
    - Plain Text (.txt)
    """
    
    if not workflow_app:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Workflow not initialized. Please try again later."
        )
    
    # Validate content_type if provided
    if content_type and content_type not in PROMPT_TEMPLATES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid content_type. Must be one of: {list(PROMPT_TEMPLATES.keys())}"
        )
    
    # Validate file type
    allowed_extensions = ['.pdf', '.docx', '.txt']
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file_ext}. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Extract text from file
        try:
            source_content = extract_text_from_file(
                io.BytesIO(file_content),
                file.filename
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
        if not source_content.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No text content could be extracted from the file"
            )
        
        # Create a unique thread ID for this request
        thread_id = f"request-{uuid.uuid4()}"
        
        # Initialize fresh state
        initial_state = {
            "query": query,
            "source_content": source_content,
            "content_type": content_type,
            "vector_db_ready": False,
            "retrieved_context": None,
            "generated_content": None,
            "source_documents": None,
            "error": None,
        }
        
        # Execute workflow
        config = {"configurable": {"thread_id": thread_id}}
        final_state = workflow_app.invoke(initial_state, config)
        
        # Check for errors
        if final_state.get("error"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=final_state["error"]
            )
        
        # Check if content was generated
        if not final_state.get("generated_content"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Content generation failed without error message"
            )
        
        # Format source documents
        sources = []
        if final_state.get("source_documents"):
            for doc in final_state["source_documents"]:
                sources.append(
                    SourceDocument(
                        source=file.filename,
                        page=doc.metadata.get("page", 0),
                        content_preview=doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
                    )
                )
        
        # Return successful response
        return ContentGenerationResponse(
            success=True,
            content_type=final_state["content_type"],
            generated_content=final_state["generated_content"],
            sources=sources,
            error=None,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during file processing: {str(e)}"
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler for unexpected errors"""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"Internal server error: {str(exc)}"},
    )


if __name__ == "__main__":
    import uvicorn
    
    # Run the API server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable auto-reload during development
        log_level="info",
    )
