"""
Template Selection Agent

This agent is responsible for:
- Analyzing user queries
- Intelligently selecting the best content template
- Using LLM reasoning for optimal format selection
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..models import WorkflowState
from ..config import (
    MODEL_NAME,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    TEMPLATE_SELECTION_TEMPERATURE,
    PROMPT_TEMPLATES,
    TEMPLATE_SELECTION_SYSTEM_PROMPT,
)


def template_selection_agent(state: WorkflowState) -> WorkflowState:
    """
    Agent responsible for deciding which content template to use.
    Uses LLM to intelligently select the best template based on the query.
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated workflow state with content_type selected
    """
    print("🤔 [Template Selection Agent] Analyzing query to select best template...")
    
    # If content_type is already specified, use it
    if state.get("content_type") and state["content_type"] in PROMPT_TEMPLATES:
        print(f"✅ Using pre-specified template: {state['content_type']}")
        return state
    
    try:
        # Initialize LLM for template selection
        llm = ChatOpenAI(
            model=MODEL_NAME,
            temperature=TEMPLATE_SELECTION_TEMPERATURE,
            openai_api_key=OPENROUTER_API_KEY,
            openai_api_base=OPENROUTER_BASE_URL
        )
        
        # Create prompt for template selection
        selection_prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=TEMPLATE_SELECTION_SYSTEM_PROMPT),
            HumanMessage(content=f"Query: {state['query']}\n\nBest content type:")
        ])
        
        # Get template selection
        response = llm.invoke(selection_prompt.format_messages())
        selected_type = response.content.strip().lower()
        
        # Validate selection
        if selected_type not in PROMPT_TEMPLATES:
            print(f"⚠️  LLM selected invalid type '{selected_type}', defaulting to linkedin_post")
            selected_type = "linkedin_post"
        
        state["content_type"] = selected_type
        print(f"✅ Selected template: {selected_type}")
        
    except Exception as e:
        state["error"] = f"Template selection error: {str(e)}"
        state["content_type"] = "linkedin_post"  # Fallback
        print(f"⚠️  Error in selection, defaulting to linkedin_post: {str(e)}")
    
    return state
