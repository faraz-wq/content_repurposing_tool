"""
API Models for Content Repurposing Engine

Request and response models for the REST API.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class ContentGenerationRequest(BaseModel):
    """Request model for content generation"""
    query: str = Field(..., description="The topic or query to generate content for", min_length=1, max_length=1000)
    source_content: Optional[str] = Field(None, description="Source content text (if not uploading a file)")
    content_type: Optional[str] = Field(None, description="Type of content to generate. If not provided, AI will auto-select")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "Benefits of renewable energy",
                "source_content": "Renewable energy sources like solar and wind...",
                "content_type": "linkedin_post"
            }
        }


class SourceDocument(BaseModel):
    """Source document citation"""
    source: str = Field(..., description="Source file name")
    page: int = Field(..., description="Page number")
    content_preview: str = Field(..., description="Preview of the content (first 100 chars)")


class ContentGenerationResponse(BaseModel):
    """Response model for content generation"""
    success: bool = Field(..., description="Whether the generation was successful")
    content_type: str = Field(..., description="Type of content generated")
    generated_content: str = Field(..., description="The generated content")
    sources: List[SourceDocument] = Field(default_factory=list, description="Source documents used")
    error: Optional[str] = Field(None, description="Error message if generation failed")
    cached: bool = Field(default=False, description="Whether this result came from cache")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "content_type": "linkedin_post",
                "generated_content": "🌟 Did you know the renewable energy sector...",
                "sources": [
                    {
                        "source": "impact-report.pdf",
                        "page": 21,
                        "content_preview": "The renewable energy sector is expected to create..."
                    }
                ],
                "error": None,
                "cached": False
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    vector_db_ready: bool = Field(..., description="Whether vector database is initialized")
    available_templates: List[str] = Field(..., description="Available content templates")


class ErrorResponse(BaseModel):
    """Error response model"""
    detail: str = Field(..., description="Error details")
