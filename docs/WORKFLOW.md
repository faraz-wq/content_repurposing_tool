# Content Repurposing Engine - LangGraph Workflow

## Architecture Overview

This application uses a **LangGraph multi-agent workflow** with three specialized agents:

```
┌─────────────────────────────────────────────────────────────┐
│                    WORKFLOW EXECUTION                        │
└─────────────────────────────────────────────────────────────┘

    User Query + Optional Content Type
                    ↓
    ┌───────────────────────────────────┐
    │  AGENT 1: Document Processing     │
    │  ────────────────────────────────│
    │  • Loads PDF documents            │
    │  • Chunks text (800 chars)        │
    │  • Stores in ChromaDB             │
    │  • Validates DB readiness         │
    └───────────────┬───────────────────┘
                    ↓
            [DB Ready? Yes/No]
                    ↓ Yes
    ┌───────────────────────────────────┐
    │  AGENT 2: Template Selection      │
    │  ────────────────────────────────│
    │  • Analyzes user query            │
    │  • Uses LLM to select best format │
    │  • Options:                       │
    │    - linkedin_post                │
    │    - linkedin_article             │
    │    - twitter_thread               │
    │    - email_chain                  │
    └───────────────┬───────────────────┘
                    ↓
        [Template Selected? Yes/No]
                    ↓ Yes
    ┌───────────────────────────────────┐
    │  AGENT 3: Content Generation      │
    │  ────────────────────────────────│
    │  • Retrieves relevant chunks (k=5)│
    │  • Formats with selected template │
    │  • Generates content via LLM      │
    │  • Returns content + sources      │
    └───────────────┬───────────────────┘
                    ↓
            Generated Content
```

## Key Features

### 1. **Stateful Workflow**
- Uses `WorkflowState` TypedDict to pass data between agents
- Maintains context throughout the entire pipeline
- Supports checkpointing for resumability

### 2. **Conditional Routing**
- Smart routing based on agent outcomes
- Fails fast if document processing fails
- Graceful error handling at each stage

### 3. **Intelligent Template Selection**
- If user doesn't specify content type, Agent 2 auto-selects
- Uses LLM reasoning to pick the best format
- Fallback to `linkedin_post` if selection fails

### 4. **Memory & Persistence**
- ChromaDB persists vector embeddings
- LangGraph MemorySaver for workflow state
- Separate thread IDs for CLI vs interactive mode

## Usage

### CLI Mode (with auto-selection)
```bash
python langgraph_workflow.py --query "Impact of AI on education"
```

### CLI Mode (with specified type)
```bash
python langgraph_workflow.py --query "Climate change solutions" --type twitter_thread
```

### Interactive Mode
```bash
python langgraph_workflow.py
```

## State Schema

```python
class WorkflowState(TypedDict):
    query: str                    # User's input query
    content_type: str | None      # Selected template type
    vector_db_ready: bool         # DB initialization status
    retrieved_context: str | None # Retrieved document chunks
    generated_content: str | None # Final generated content
    source_documents: list | None # Source citations
    error: str | None             # Error messages
```

## Agent Responsibilities

### Agent 1: Document Processing
- **Input**: PDF file path
- **Output**: `vector_db_ready` flag
- **Actions**:
  - Load PDF using PyPDFLoader
  - Split into chunks (800 chars, 100 overlap)
  - Embed using HuggingFace (all-MiniLM-L6-v2)
  - Store in ChromaDB
  - Persist to disk

### Agent 2: Template Selection
- **Input**: User query, optional content_type
- **Output**: `content_type` selection
- **Actions**:
  - If type provided, validate and use it
  - Otherwise, use LLM to analyze query
  - Select best template from 4 options
  - Fallback to linkedin_post if needed

### Agent 3: Content Generation
- **Input**: Query, content_type, vector_db
- **Output**: `generated_content`, `source_documents`
- **Actions**:
  - Retrieve top 5 relevant chunks
  - Format with selected template
  - Generate content using OpenRouter LLM
  - Return content with source citations

## Configuration

Set these in your `.env` file:

```bash
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_MODEL=openai/gpt-4o
```

## Dependencies

```
langgraph
langgraph-checkpoint
langchain
langchain-chroma
langchain-openai
langchain-huggingface
```

Install with:
```bash
pip install -r requirements.txt
```
