#!/usr/bin/env python3
"""
Content Repurposing Engine - Main Entry Point

A LangGraph-based multi-agent system for repurposing content into various formats.
"""

import os
import argparse
from src import create_workflow, PROMPT_TEMPLATES


def display_results(final_state: dict):
    """
    Display the results of the workflow execution.
    
    Args:
        final_state: Final state after workflow execution
    """
    if final_state.get("error"):
        print(f"\n❌ Error: {final_state['error']}")
    elif final_state.get("generated_content"):
        print(f"\n{'='*60}")
        print(f"📝 Generated {final_state['content_type'].upper()}")
        print(f"{'='*60}\n")
        print(final_state['generated_content'])
        
        # Print sources
        if final_state.get("source_documents"):
            print(f"\n{'='*60}")
            print("📚 Sources Used")
            print(f"{'='*60}")
            for i, doc in enumerate(final_state['source_documents']):
                source = os.path.basename(doc.metadata.get('source', 'Unknown'))
                page = doc.metadata.get('page', 'N/A')
                print(f"[{i+1}] {source} (Page {page})")


def run_cli_mode(app, query: str, content_type: str = None):
    """
    Run the workflow in CLI mode.
    
    Args:
        app: Compiled LangGraph application
        query: User query/topic
        content_type: Optional content type (will auto-select if None)
    """
    initial_state = {
        "query": query,
        "content_type": content_type,
        "vector_db_ready": False,
        "retrieved_context": None,
        "generated_content": None,
        "source_documents": None,
        "error": None
    }
    
    # Run workflow
    config = {"configurable": {"thread_id": "cli"}}
    final_state = app.invoke(initial_state, config)
    
    # Display results
    display_results(final_state)


def run_interactive_mode(app):
    """
    Run the workflow in interactive mode.
    
    Args:
        app: Compiled LangGraph application
    """
    print("💡 Available content types:")
    for ct in PROMPT_TEMPLATES.keys():
        print(f"   - {ct}")
    print("\n🤖 Leave content type blank for AI auto-selection!\n")
    
    while True:
        query = input("\n📝 Topic (or 'exit'): ")
        if query.lower() in ["exit", "quit"]:
            break
        
        content_type = input(f"🎯 Content Type (press Enter for auto-select): ").strip()
        
        if content_type and content_type not in PROMPT_TEMPLATES:
            print("❌ Invalid content type!")
            continue
        
        # Prepare initial state
        initial_state = {
            "query": query,
            "content_type": content_type if content_type else None,
            "vector_db_ready": False,
            "retrieved_context": None,
            "generated_content": None,
            "source_documents": None,
            "error": None
        }
        
        try:
            # Run workflow
            config = {"configurable": {"thread_id": "interactive"}}
            final_state = app.invoke(initial_state, config)
            
            # Display results
            display_results(final_state)
        
        except Exception as e:
            print(f"❌ Error: {e}")


def main():
    """Main entry point for the application."""
    print("🚀 --- Content Repurposing Engine (LangGraph Workflow) ---\n")
    
    parser = argparse.ArgumentParser(
        description="Content Repurposing Engine with LangGraph",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Auto-select template
  python main.py --query "Impact of AI on education"
  
  # Specify template
  python main.py --query "Climate change solutions" --type twitter_thread
  
  # Interactive mode
  python main.py
        """
    )
    parser.add_argument(
        "--query", 
        type=str, 
        help="The topic or query to generate content for"
    )
    parser.add_argument(
        "--type", 
        type=str, 
        choices=PROMPT_TEMPLATES.keys(), 
        help="Type of content to generate (optional, will auto-select if not provided)"
    )
    
    args = parser.parse_args()

    # Create workflow
    print("🔧 Initializing workflow...\n")
    app = create_workflow()
    
    if args.query:
        # CLI Mode
        run_cli_mode(app, args.query, args.type)
    else:
        # Interactive Mode
        run_interactive_mode(app)


if __name__ == "__main__":
    main()
