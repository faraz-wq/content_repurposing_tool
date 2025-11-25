"""
Content Repurposing Engine - FastAPI Application

A scalable REST API for content repurposing using LangGraph multi-agent workflow.
Designed for multi-user scenarios with stateless operation and context management.
"""

import os
import io
import uuid
import time
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import json
import asyncio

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
from src.database import (
    db_manager,
    session_manager,
    query_manager,
    cache_manager,
    document_manager
)


# Global workflow instance (shared across requests for efficiency)
workflow_app = None
startup_time = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    Initializes the workflow and database connections at startup.
    """
    global workflow_app, startup_time
    
    print("🚀 Initializing Content Repurposing Engine API...")
    startup_time = time.time()
    
    # Initialize database connections
    try:
        await db_manager.initialize()
        print("✅ Database connections initialized")
    except Exception as e:
        print(f"❌ Failed to initialize databases: {e}")
        raise
    
    # Initialize workflow once at startup
    try:
        workflow_app = create_workflow()
        print("✅ Workflow initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize workflow: {e}")
        raise
    
    print("✅ API ready to accept requests")
    
    yield
    
    # Cleanup on shutdown
    print("🛑 Shutting down Content Repurposing Engine API...")
    await db_manager.close()
    workflow_app = None
    print("✅ Shutdown complete")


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
    
    # Validate that source_content is provided
    if not request.source_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="source_content is required. Please provide text content or use the /api/v1/generate-from-file endpoint to upload a file."
        )
    
    # Create session and thread ID
    session_id = f"session-{uuid.uuid4()}"
    thread_id = f"request-{uuid.uuid4()}"
    
    # Create session in database
    try:
        await session_manager.create_session(session_id)
    except Exception as e:
        print(f"⚠️  Failed to create session: {e}")
    
    # Check cache first
    try:
        cached_result = await cache_manager.get_cached_content(
            request.query,
            request.source_content,
            request.content_type or "auto"
        )
        
        if cached_result:
            return ContentGenerationResponse(
                success=True,
                session_id=session_id,
                content_type=request.content_type or "auto",
                generated_content=cached_result["generated_content"],
                sources=[SourceDocument(**s) for s in cached_result.get("sources", [])],
                error=None,
                cached=True
            )
    except Exception as e:
        print(f"⚠️  Cache check failed: {e}")
    
    # Create query record
    start_time = time.time()
    query_id = None
    try:
        query_id = await query_manager.create_query(
            session_id,
            request.query,
            request.source_content,
            request.content_type
        )
    except Exception as e:
        print(f"⚠️  Failed to create query record: {e}")
    
    # Initialize fresh state for this request
    initial_state = {
        "query": request.query,
        "source_content": request.source_content,
        "content_type": request.content_type,
        "retrieval_k": request.retrieval_k,  # Optional custom k value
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
        
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Check for errors
        if final_state.get("error"):
            # Update query status
            if query_id:
                try:
                    await query_manager.update_query_status(
                        query_id, "failed", processing_time_ms, final_state["error"]
                    )
                except Exception as e:
                    print(f"⚠️  Failed to update query status: {e}")
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=final_state["error"]
            )
        
        # Check if content was generated
        if not final_state.get("generated_content"):
            if query_id:
                try:
                    await query_manager.update_query_status(
                        query_id, "failed", processing_time_ms, 
                        "Content generation failed without error message"
                    )
                except Exception as e:
                    print(f"⚠️  Failed to update query status: {e}")
            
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
        
        # Update query status to completed
        if query_id:
            try:
                await query_manager.update_query_status(
                    query_id, "completed", processing_time_ms
                )
            except Exception as e:
                print(f"⚠️  Failed to update query status: {e}")
        
        # Cache the result
        try:
            await cache_manager.cache_content(
                request.query,
                request.source_content,
                final_state["content_type"],
                final_state["generated_content"],
                [s.dict() for s in sources]
            )
        except Exception as e:
            print(f"⚠️  Failed to cache result: {e}")
        
        # Return successful response
        return ContentGenerationResponse(
            success=True,
            session_id=session_id,
            content_type=final_state["content_type"],
            generated_content=final_state["generated_content"],
            sources=sources,
            error=None,
            cached=False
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
    "/api/v1/generate-stream",
    status_code=status.HTTP_200_OK,
    tags=["Content Generation"],
)
async def generate_content_stream(request: ContentGenerationRequest):
    """
    Stream content generation based on the provided query and content type.
    Returns Server-Sent Events (SSE).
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
    
    # Validate that source_content is provided
    if not request.source_content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="source_content is required."
        )
    
    # Create session and thread ID
    session_id = f"session-{uuid.uuid4()}"
    thread_id = f"request-{uuid.uuid4()}"
    
    # Create session in database
    try:
        await session_manager.create_session(session_id)
    except Exception as e:
        print(f"⚠️  Failed to create session: {e}")

    async def event_generator():
        # Send session ID first
        yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"

        # Check cache first
        try:
            cached_result = await cache_manager.get_cached_content(
                request.query,
                request.source_content,
                request.content_type or "auto"
            )

            if cached_result:
                # Stream cached content
                yield f"data: {json.dumps({'type': 'start', 'content_type': cached_result.get('content_type', 'auto')})}\n\n"
                
                # Stream the content in chunks to simulate generation (or just one big chunk)
                content = cached_result["generated_content"]
                chunk_size = 100
                for i in range(0, len(content), chunk_size):
                    chunk = content[i:i+chunk_size]
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"
                    await asyncio.sleep(0.01)  # Small delay for effect
                
                # Stream sources
                sources = [SourceDocument(**s).dict() for s in cached_result.get("sources", [])]
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
                
                yield f"data: {json.dumps({'type': 'end', 'cached': True})}\n\n"
                return
        except Exception as e:
            print(f"⚠️  Cache check failed: {e}")
        
        # Create query record
        start_time = time.time()
        query_id = None
        try:
            query_id = await query_manager.create_query(
                session_id,
                request.query,
                request.source_content,
                request.content_type
            )
        except Exception as e:
            print(f"⚠️  Failed to create query record: {e}")
        
        # Initialize fresh state
        initial_state = {
            "query": request.query,
            "source_content": request.source_content,
            "content_type": request.content_type,
            "retrieval_k": request.retrieval_k,  # Optional custom k value
            "vector_db_ready": False,
            "retrieved_context": None,
            "generated_content": None,
            "source_documents": None,
            "error": None,
        }
        
        config = {"configurable": {"thread_id": thread_id}}
        
        full_content = ""
        final_content_type = request.content_type
        sources = []
        error_occurred = None
        
        try:
            # Stream events from the workflow
            async for event in workflow_app.astream_events(initial_state, config, version="v1"):
                kind = event["event"]
                
                # Handle different event types
                if kind == "on_chat_model_stream":
                    content = event["data"]["chunk"].content
                    if content:
                        full_content += content
                        # Split content into smaller chunks for more granular streaming
                        chunk_size = max(1, len(content) // 3) if len(content) > 5 else len(content)
                        for i in range(0, len(content), chunk_size):
                            mini_chunk = content[i:i+chunk_size]
                            yield f"data: {json.dumps({'type': 'token', 'content': mini_chunk})}\n\n"
                            await asyncio.sleep(0.01)  # Small delay for smoother streaming
                
                elif kind == "on_chain_end":
                    # Check if this is the end of the main workflow
                    if event["name"] == "LangGraph":
                        output = event["data"].get("output")
                        if output:
                            if output.get("content_type"):
                                final_content_type = output["content_type"]
                                yield f"data: {json.dumps({'type': 'start', 'content_type': final_content_type})}\n\n"
                            
                            if output.get("source_documents"):
                                raw_sources = output["source_documents"]
                                sources = []
                                for doc in raw_sources:
                                    sources.append({
                                        "source": os.path.basename(doc.metadata.get("source", "Unknown")),
                                        "page": doc.metadata.get("page", 0),
                                        "content_preview": doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
                                    })
                                yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
                            
                            if output.get("error"):
                                error_occurred = output["error"]
                                yield f"data: {json.dumps({'type': 'error', 'error': error_occurred})}\n\n"

            # End of stream
            yield f"data: {json.dumps({'type': 'end', 'cached': False})}\n\n"
            
            # Post-processing: Update DB and Cache
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            if query_id:
                status = "failed" if error_occurred else "completed"
                try:
                    await query_manager.update_query_status(
                        query_id, status, processing_time_ms, error_occurred
                    )
                except Exception as e:
                    print(f"⚠️  Failed to update query status: {e}")
            
            if not error_occurred and full_content:
                try:
                    await cache_manager.cache_content(
                        request.query,
                        request.source_content,
                        final_content_type,
                        full_content,
                        sources
                    )
                except Exception as e:
                    print(f"⚠️  Failed to cache result: {e}")
                    
        except Exception as e:
            print(f"❌ Streaming error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
            
            if query_id:
                try:
                    await query_manager.update_query_status(
                        query_id, "failed", int((time.time() - start_time) * 1000), str(e)
                    )
                except:
                    pass

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post(
    "/api/v1/generate-from-file-stream",
    status_code=status.HTTP_200_OK,
    tags=["Content Generation"],
)
async def generate_content_from_file_stream(
    file: UploadFile = File(..., description="Source file (PDF, DOCX, or TXT)"),
    query: str = Form(..., description="The topic or query to generate content for"),
    content_type: str = Form(None, description="Type of content to generate (optional)"),
    retrieval_k: int = Form(None, description="Number of chunks to retrieve (optional, 1-20)"),
):
    """
    Stream content generation from an uploaded file.
    Returns Server-Sent Events (SSE).

    - **file**: Upload a PDF, DOCX, or TXT file containing source content
    - **query**: The topic or query to generate content for
    - **content_type**: Type of content to generate (optional, AI will auto-select if not provided)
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

        # Create session and thread ID
        session_id = f"session-{uuid.uuid4()}"
        thread_id = f"request-{uuid.uuid4()}"

        # Create session in database
        try:
            await session_manager.create_session(session_id)
        except Exception as e:
            print(f"⚠️  Failed to create session: {e}")

        async def event_generator():
            # Send session ID first
            yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"

            # Create query record
            start_time = time.time()
            query_id = None
            try:
                query_id = await query_manager.create_query(
                    session_id,
                    query,
                    source_content,
                    content_type
                )
            except Exception as e:
                print(f"⚠️  Failed to create query record: {e}")

            # Initialize fresh state
            initial_state = {
                "query": query,
                "source_content": source_content,
                "content_type": content_type,
                "retrieval_k": retrieval_k,  # Optional custom k value
                "vector_db_ready": False,
                "retrieved_context": None,
                "generated_content": None,
                "source_documents": None,
                "error": None,
            }

            config = {"configurable": {"thread_id": thread_id}}

            full_content = ""
            final_content_type = content_type
            sources = []
            error_occurred = None

            try:
                # Stream events from the workflow
                async for event in workflow_app.astream_events(initial_state, config, version="v1"):
                    kind = event["event"]

                    # Handle different event types
                    if kind == "on_chat_model_stream":
                        content = event["data"]["chunk"].content
                        if content:
                            full_content += content
                            # Split content into smaller chunks for more granular streaming
                            chunk_size = max(1, len(content) // 3) if len(content) > 5 else len(content)
                            for i in range(0, len(content), chunk_size):
                                mini_chunk = content[i:i+chunk_size]
                                yield f"data: {json.dumps({'type': 'token', 'content': mini_chunk})}\n\n"
                                await asyncio.sleep(0.01)  # Small delay for smoother streaming

                    elif kind == "on_chain_end":
                        # Check if this is the end of the main workflow
                        if event["name"] == "LangGraph":
                            output = event["data"].get("output")
                            if output:
                                if output.get("content_type"):
                                    final_content_type = output["content_type"]
                                    yield f"data: {json.dumps({'type': 'start', 'content_type': final_content_type})}\n\n"

                                if output.get("source_documents"):
                                    raw_sources = output["source_documents"]
                                    sources = []
                                    for doc in raw_sources:
                                        sources.append({
                                            "source": file.filename,
                                            "page": doc.metadata.get("page", 0),
                                            "content_preview": doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
                                        })
                                    yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"

                                if output.get("error"):
                                    error_occurred = output["error"]
                                    yield f"data: {json.dumps({'type': 'error', 'error': error_occurred})}\n\n"

                # End of stream
                yield f"data: {json.dumps({'type': 'end', 'cached': False})}\n\n"

                # Post-processing: Update DB and Cache
                processing_time_ms = int((time.time() - start_time) * 1000)

                if query_id:
                    status = "failed" if error_occurred else "completed"
                    try:
                        await query_manager.update_query_status(
                            query_id, status, processing_time_ms, error_occurred
                        )
                    except Exception as e:
                        print(f"⚠️  Failed to update query status: {e}")

                if not error_occurred and full_content:
                    try:
                        await cache_manager.cache_content(
                            query,
                            source_content,
                            final_content_type,
                            full_content,
                            sources
                        )
                    except Exception as e:
                        print(f"⚠️  Failed to cache result: {e}")

            except Exception as e:
                print(f"❌ Streaming error: {e}")
                yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

                if query_id:
                    try:
                        await query_manager.update_query_status(
                            query_id, "failed", int((time.time() - start_time) * 1000), str(e)
                        )
                    except:
                        pass

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during file processing: {str(e)}"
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
    retrieval_k: int = Form(None, description="Number of chunks to retrieve (optional, 1-20)"),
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

        # Create session and thread ID
        session_id = f"session-{uuid.uuid4()}"
        thread_id = f"request-{uuid.uuid4()}"

        # Create session in database
        try:
            await session_manager.create_session(session_id)
        except Exception as e:
            print(f"⚠️  Failed to create session: {e}")
        
        # Initialize fresh state
        initial_state = {
            "query": query,
            "source_content": source_content,
            "content_type": content_type,
            "retrieval_k": retrieval_k,  # Optional custom k value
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
            session_id=session_id,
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
