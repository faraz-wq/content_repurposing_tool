"""
Content Generation Agent

This agent is responsible for:
- Retrieving relevant context from ChromaDB
- Formatting prompts with the selected template
- Generating final content using LLM
- Tracking source documents
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from ..models import WorkflowState
from ..agents.document_processor import get_vector_db
from ..config import (
    MODEL_NAME,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    get_retrieval_k,
    CONTENT_GENERATION_TEMPERATURE,
    PROMPT_TEMPLATES,
)


def content_generation_agent(state: WorkflowState) -> WorkflowState:
    """
    Agent responsible for retrieving relevant context and generating content
    based on the selected template.
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated workflow state with generated_content and source_documents
    """
    print(f"✍️  [Content Generation Agent] Generating {state['content_type']}...")
    
    try:
        # Get the vector database from global storage using collection_id
        collection_id = state.get("_db_collection_id")
        
        if not collection_id:
            state["error"] = "Vector database collection ID not found"
            return state
        
        vector_db = get_vector_db(collection_id)
        
        if not vector_db:
            state["error"] = "Vector database not available"
            return state

        # Determine dynamic k value based on content type and custom override
        k = get_retrieval_k(
            content_type=state.get("content_type"),
            custom_k=state.get("retrieval_k")  # Allow custom override from request
        )

        # Retrieve relevant documents
        retriever = vector_db.as_retriever(search_kwargs={"k": k})
        docs = retriever.invoke(state["query"])

        # Combine context from retrieved documents
        context = "\n\n".join([doc.page_content for doc in docs])
        state["retrieved_context"] = context
        state["source_documents"] = docs

        print(f"📚 Retrieved {len(docs)} relevant document chunks (k={k} for {state['content_type']})")
        
        # Initialize LLM for content generation
        llm = ChatOpenAI(
            model=MODEL_NAME,
            temperature=CONTENT_GENERATION_TEMPERATURE,
            openai_api_key=OPENROUTER_API_KEY,
            openai_api_base=OPENROUTER_BASE_URL,
            streaming=True
        )
        
        # Get the appropriate template
        template = PROMPT_TEMPLATES[state["content_type"]]
        
        # Format prompt with context and query
        formatted_prompt = template.format(
            context=context,
            question=state["query"]
        )
        
        # Generate content
        response = llm.invoke([HumanMessage(content=formatted_prompt)])
        state["generated_content"] = response.content
        
        print("✅ Content generated successfully!")
        
    except Exception as e:
        state["error"] = f"Content generation error: {str(e)}"
        print(f"❌ Error: {e}")
    
    return state
