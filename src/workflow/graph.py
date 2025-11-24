"""
LangGraph Workflow Graph

This module defines the workflow graph that orchestrates the three agents:
1. Document Processing Agent
2. Template Selection Agent
3. Content Generation Agent
"""

from typing import Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from ..models import WorkflowState
from ..agents import (
    document_processing_agent,
    template_selection_agent,
    content_generation_agent,
)


def should_continue_after_doc_processing(state: WorkflowState) -> Literal["template_selection", "end"]:
    """
    Route based on whether document processing succeeded.
    
    Args:
        state: Current workflow state
        
    Returns:
        Next node to execute: "template_selection" or "end"
    """
    if state.get("vector_db_ready"):
        return "template_selection"
    return "end"


def should_continue_after_template_selection(state: WorkflowState) -> Literal["content_generation", "end"]:
    """
    Route based on whether template selection succeeded.
    
    Args:
        state: Current workflow state
        
    Returns:
        Next node to execute: "content_generation" or "end"
    """
    if state.get("content_type") and not state.get("error"):
        return "content_generation"
    return "end"


def create_workflow():
    """
    Create and compile the LangGraph workflow.
    
    The workflow follows this structure:
    
    START → Document Processing → Template Selection → Content Generation → END
            ↓ (if error)         ↓ (if error)
            END                  END
    
    Returns:
        Compiled LangGraph application with memory checkpointing
    """
    # Initialize the graph
    workflow = StateGraph(WorkflowState)
    
    # Add nodes (agents)
    workflow.add_node("document_processing", document_processing_agent)
    workflow.add_node("template_selection", template_selection_agent)
    workflow.add_node("content_generation", content_generation_agent)
    
    # Set entry point
    workflow.set_entry_point("document_processing")
    
    # Add conditional edges with routing logic
    workflow.add_conditional_edges(
        "document_processing",
        should_continue_after_doc_processing,
        {
            "template_selection": "template_selection",
            "end": END
        }
    )
    
    workflow.add_conditional_edges(
        "template_selection",
        should_continue_after_template_selection,
        {
            "content_generation": "content_generation",
            "end": END
        }
    )
    
    # Content generation always ends the workflow
    workflow.add_edge("content_generation", END)
    
    # Compile with memory checkpointing for state persistence
    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    
    return app
