#!/bin/bash

# Test script for LangGraph workflow

echo "🧪 Testing LangGraph Content Repurposing Workflow"
echo "=================================================="
echo ""

# Check if .env is configured
if ! grep -q "OPENROUTER_API_KEY=.*[^=]$" .env 2>/dev/null; then
    echo "⚠️  WARNING: OPENROUTER_API_KEY not set in .env file"
    echo "Please update your .env file with your OpenRouter API key"
    echo ""
fi

if ! grep -q "OPENROUTER_MODEL=.*[^=]$" .env 2>/dev/null; then
    echo "⚠️  WARNING: OPENROUTER_MODEL not set in .env file"
    echo "Please update your .env file with your preferred model"
    echo ""
fi

echo "Test 1: Auto-select template for a query"
echo "─────────────────────────────────────────"
./venv/bin/python langgraph_workflow.py --query "How to build sustainable communities"

echo ""
echo ""
echo "Test 2: Specific template (twitter_thread)"
echo "─────────────────────────────────────────"
./venv/bin/python langgraph_workflow.py --query "Benefits of renewable energy" --type twitter_thread

echo ""
echo "✅ Tests complete!"
