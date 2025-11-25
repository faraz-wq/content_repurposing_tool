# 🚀 Content Repurposing Engine

An AI-powered content repurposing platform that transforms your source content into multiple engaging formats using a sophisticated LangGraph multi-agent workflow.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Latest-purple.svg)](https://github.com/langchain-ai/langgraph)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🎥 Demo Video

Watch the Content Repurposing Engine in action:

[![Demo Video](https://img.shields.io/badge/▶️_Watch_Demo-Google_Drive-red?style=for-the-badge)](https://drive.google.com/file/d/15DADGPF8qkvoYNk7Y1hfrY58hplh8s6Z/view?usp=sharing)

**[Click here to view the demo video](https://drive.google.com/file/d/15DADGPF8qkvoYNk7Y1hfrY58hplh8s6Z/view?usp=sharing)** - See how the multi-agent workflow transforms source content into platform-optimized formats in real-time!

---

## 📌 A. Problem Statement

Content creators face a significant challenge: **creating engaging content across multiple platforms is time-consuming and resource-intensive**. Each platform (LinkedIn, Twitter, Email) requires different formats, tones, and structures. Manually repurposing a single piece of content for multiple channels can take hours, leading to:

- **Inefficiency**: Creators spend more time reformatting than creating
- **Inconsistency**: Different versions may have varying quality or messaging
- **Limited Reach**: Good content doesn't get distributed across all relevant platforms
- **Scalability Issues**: Manual repurposing doesn't scale for high-volume content needs

**The Core Problem**: How can we intelligently transform a single piece of source content into multiple platform-optimized formats while maintaining quality, context, and relevance?

---

## 📌 B. Solution Overview

The **Content Repurposing Engine** is an AI-powered platform that automatically transforms source content into multiple engaging formats using a sophisticated multi-agent workflow built with LangGraph.

### 🎯 Our AI Approach

We employ a **three-agent orchestration system** that mimics how a professional content team works:

1. **Document Processing Agent**: Acts as a librarian, organizing and indexing your content
2. **Template Selection Agent**: Functions as a content strategist, choosing the optimal format
3. **Content Generation Agent**: Works as a skilled writer, crafting platform-specific content

### 🔑 Key Innovations

- **Intelligent Context Retrieval**: Uses RAG (Retrieval-Augmented Generation) with ChromaDB vector database to ensure generated content stays faithful to source material
- **Dynamic Template Selection**: AI automatically selects the best content format based on your query, or you can specify your preference
- **Streaming Generation**: Real-time content streaming for immediate feedback
- **Smart Caching**: Redis-based caching prevents redundant generation and improves response times
- **Session Management**: PostgreSQL-backed session tracking for multi-user scenarios

### 💡 Expected Impact & Value

- **10x Faster**: Reduce content repurposing time from hours to seconds
- **Consistent Quality**: AI ensures uniform tone and messaging across all formats
- **Scalable**: Handle multiple users and concurrent requests efficiently
- **Cost-Effective**: Reduce content creation costs by automating repetitive tasks
- **Data-Driven**: Track usage patterns and optimize content strategies

### 🎨 Supported Content Formats

- **LinkedIn Posts**: Short, engaging posts (150 words max) optimized for professional engagement
- **LinkedIn Articles**: Long-form professional articles (800-1000 words) with deep insights
- **Twitter Threads**: Viral thread format (max 10 tweets) with hooks and engagement tactics
- **Email Chains**: 3-part email nurture sequences for audience building

---

## 📌 C. Architecture Diagram

![Architecture Diagram](docs/architecture_diagram.png)

### Workflow Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    USER INPUT                                │
│  Source Content + Query + Content Type (optional)           │
└────────────────────┬────────────────────────────────────────┘
                     ↓
     ┌───────────────────────────────────┐
     │  AGENT 1: Document Processing     │
     │  ────────────────────────────────│
     │  • Chunks source text             │
     │  • Creates embeddings             │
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
     │  • Validates template choice      │
     └───────────────┬───────────────────┘
                     ↓
         [Template Selected? Yes/No]
                     ↓ Yes
     ┌───────────────────────────────────┐
     │  AGENT 3: Content Generation      │
     │  ────────────────────────────────│
     │  • Retrieves relevant chunks      │
     │  • Formats with template          │
     │  • Generates content via LLM      │
     │  • Returns content + sources      │
     └───────────────┬───────────────────┘
                     ↓
     ┌───────────────────────────────────┐
     │  Generated Content + Citations    │
     └───────────────────────────────────┘
```

### Component Architecture

- **Frontend**: Modern web UI with real-time streaming (HTML/CSS/JavaScript)
- **Backend**: FastAPI REST API with async support
- **Workflow Engine**: LangGraph for multi-agent orchestration
- **Vector Database**: ChromaDB for semantic search and context retrieval
- **Caching Layer**: Redis for performance optimization
- **Session Store**: PostgreSQL for user session management
- **LLM Provider**: OpenRouter (supports multiple models including GPT-4)

---

## 📌 D. Tech Stack

### Core Framework
- **Python 3.10+**: Primary programming language
- **FastAPI**: High-performance async web framework
- **LangGraph**: Multi-agent workflow orchestration
- **LangChain**: LLM application framework

### AI & ML
- **OpenRouter API**: LLM provider (Grok-4 fast)
- **HuggingFace Transformers**: Embedding models (`all-MiniLM-L6-v2`)
- **Sentence Transformers**: Text embedding generation

### Data & Storage
- **ChromaDB**: Vector database for semantic search
- **PostgreSQL**: Relational database for sessions and queries
- **Redis**: In-memory cache for performance
- **asyncpg**: Async PostgreSQL driver
- **psycopg2**: PostgreSQL adapter

### Document Processing
- **PyPDF**: PDF text extraction
- **python-docx**: DOCX file processing
- **python-multipart**: File upload handling

### Development & Deployment
- **Uvicorn**: ASGI server
- **Docker & Docker Compose**: Containerization
- **python-dotenv**: Environment variable management
- **Pydantic**: Data validation

### Frontend
- **Vanilla JavaScript**: Interactive UI
- **Marked.js**: Markdown rendering
- **Server-Sent Events (SSE)**: Real-time streaming

---

## 📌 E. How to Run Your Project

### Prerequisites

- Python 3.10 or higher
- Docker and Docker Compose (for databases)
- OpenRouter API key (or compatible OpenAI API key)

### Step 1: Clone the Repository

```bash
git clone <your-repo-url>
cd Content_repurposing_engine
```

### Step 2: Set Up Environment Variables

Create a `.env` file in the project root:

```bash
# API Configuration
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=x-ai/grok-4.1-fast
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1

# Database Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=content_engine
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_postgres_password

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Application Settings
CHUNK_SIZE=800
CHUNK_OVERLAP=100
RETRIEVAL_K_DEFAULT=5
CONTENT_GENERATION_TEMPERATURE=0.7
```

### Step 3: Start Database Services

Using Docker Compose:

```bash
docker-compose up -d
```

This will start:
- PostgreSQL on port 5432
- Redis on port 6379

### Step 4: Install Python Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 5: Initialize the Database

The database tables will be created automatically on first run. You can verify by checking the logs.

### Step 6: Run the Application

#### Option A: Web Application (Recommended)

```bash
# Start the FastAPI server
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

Then open your browser and navigate to:
- **Web UI**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

#### Option B: CLI Mode

```bash
# Auto-select content type
python main.py --query "Impact of AI on education"

# Specify content type
python main.py --query "Climate change solutions" --type twitter_thread

# Interactive mode
python main.py
```

### Step 7: Using the Web Interface

1. **Upload Source Content**: Paste text or upload a file (PDF, DOCX, TXT)
2. **Start Chat**: Click "Start Chat" to initialize your session
3. **Select Content Type**: Choose from LinkedIn Post, LinkedIn Article, Twitter Thread, or Email Chain
4. **Describe Your Request**: Add specific instructions (tone, focus, etc.)
5. **Generate**: Watch as content streams in real-time
6. **Copy & Use**: Copy the generated content for your platform

### Step 8: Using the API

#### Generate Content (Streaming)

```bash
curl -X POST "http://localhost:8000/api/v1/generate-stream" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How to improve productivity with AI tools",
    "source_content": "Your long-form article or content here...",
    "content_type": "linkedin_post"
  }'
```

#### Generate from File

```bash
curl -X POST "http://localhost:8000/api/v1/generate-from-file-stream" \
  -F "file=@/path/to/document.pdf" \
  -F "query=Summarize key insights" \
  -F "content_type=twitter_thread"
```

---

## 📌 F. API Keys / Usage Notes

### Required API Keys

1. **OpenRouter API Key** (Required)
   - Sign up at: https://openrouter.ai/
   - Get your API key from the dashboard
   - Add to `.env` as `OPENROUTER_API_KEY=sk-or-v1-...`
   - Free tier available, paid plans for higher usage

2. **Alternative: OpenAI API Key**
   - If using OpenAI directly, update `.env`:
     ```
     OPENROUTER_API_KEY=sk-...
     OPENROUTER_BASE_URL=https://api.openai.com/v1
     OPENROUTER_MODEL=gpt-4o
     ```

### Database Credentials

- **PostgreSQL**: Update credentials in `.env` and `docker-compose.yml`
- **Redis**: No authentication required for local development (configure for production)

### Security Best Practices

⚠️ **IMPORTANT**: Never commit your `.env` file to version control!

- Add `.env` to `.gitignore` (already included)
- Use environment-specific `.env` files (`.env.development`, `.env.production`)
- For production, use secrets management (AWS Secrets Manager, Azure Key Vault, etc.)
- Rotate API keys regularly
- Use read-only database users where possible

### Rate Limits & Costs

- **OpenRouter**: Varies by model (check https://openrouter.ai/models)
- **Recommended Models**:
  - `openai/gpt-4o`: Best quality, higher cost (~$5/1M tokens)
  - `anthropic/claude-3.5-sonnet`: Great balance (~$3/1M tokens)
  - `meta-llama/llama-3.1-70b-instruct`: Budget-friendly (~$0.50/1M tokens)

### Configuration Tips

- **CHUNK_SIZE**: Larger chunks (800-1200) for long-form content, smaller (400-600) for tweets
- **RETRIEVAL_K**: More chunks (7-10) for articles, fewer (3-5) for posts
- **TEMPERATURE**: Lower (0.5-0.7) for factual content, higher (0.8-0.9) for creative content

---

## 📌 G. Sample Inputs & Outputs

### Example 1: LinkedIn Post Generation

**Input:**
```json
{
  "query": "Create an engaging post about the benefits of AI in healthcare",
  "source_content": "Artificial intelligence is revolutionizing healthcare through early disease detection, personalized treatment plans, and improved diagnostic accuracy. Recent studies show AI can detect certain cancers with 95% accuracy, surpassing human radiologists in some cases. AI-powered tools are also reducing administrative burden on healthcare workers, allowing them to focus more on patient care...",
  "content_type": "linkedin_post"
}
```

**Output:**
```
🏥 AI is transforming healthcare in ways we couldn't imagine just 5 years ago.

Here's what's happening RIGHT NOW:

✅ 95% accuracy in cancer detection (better than human radiologists in some cases)
✅ Personalized treatment plans based on individual patient data
✅ Reduced admin work = more time for actual patient care

The future of medicine isn't replacing doctors—it's empowering them with better tools.

What's your take on AI in healthcare? 👇

#HealthTech #ArtificialIntelligence #HealthcareInnovation
```

---

### Example 2: Twitter Thread Generation

**Input:**
```json
{
  "query": "Explain the concept of RAG (Retrieval-Augmented Generation) in simple terms",
  "source_content": "Retrieval-Augmented Generation (RAG) is a technique that enhances large language models by giving them access to external knowledge bases. Instead of relying solely on training data, RAG systems retrieve relevant information from a database before generating responses. This approach reduces hallucinations, keeps information current, and allows models to cite sources...",
  "content_type": "twitter_thread"
}
```

**Output:**
```
1/ 🧵 Let me explain RAG (Retrieval-Augmented Generation) in the simplest way possible.

Think of it as giving AI a library card. 📚

2/ Traditional LLMs are like students who only know what they memorized during training.

RAG is like letting them look up information in a library before answering.

3/ Here's how it works:

1️⃣ You ask a question
2️⃣ AI searches a knowledge base
3️⃣ Retrieves relevant info
4️⃣ Generates answer using that context

4/ Why does this matter?

✅ Reduces AI "hallucinations"
✅ Keeps information up-to-date
✅ Allows AI to cite sources
✅ More accurate, trustworthy responses

5/ Real-world example:

Without RAG: "I think the company was founded in 2015" (guessing)

With RAG: "According to the company website, it was founded in 2018" (factual)

6/ RAG is powering the next generation of AI assistants, chatbots, and knowledge systems.

It's the bridge between AI's language skills and real-world knowledge.

7/ Want to build your own RAG system?

Check out:
• LangChain
• LlamaIndex
• ChromaDB
• Pinecone

The future of AI is not just smart—it's informed. 🚀
```

---

### Example 3: LinkedIn Article Generation

**Input:**
```json
{
  "query": "Write a comprehensive article about remote work productivity",
  "source_content": "Remote work has become the new normal, but productivity challenges persist. Studies show that while 77% of remote workers report higher productivity, 30% struggle with work-life balance. Key factors include proper workspace setup, communication tools, and establishing boundaries...",
  "content_type": "linkedin_article"
}
```

**Output:**
```
# The Remote Work Productivity Paradox: How to Thrive in the New Normal

The data tells a fascinating story: 77% of remote workers report being more productive than in traditional office settings. Yet, paradoxically, 30% struggle with work-life balance, and burnout rates are climbing.

So what's really happening? And more importantly, how can you be among the productive majority?

## The Productivity Puzzle

Remote work promised freedom, flexibility, and focus. For many, it delivered. Without commutes, office politics, and constant interruptions, knowledge workers found their flow state.

But the same factors that boost productivity can also erode it...

[Article continues with 800-1000 words of comprehensive content]

## Key Takeaways

1. Design your workspace intentionally
2. Use async communication by default
3. Set clear boundaries between work and life
4. Invest in the right tools
5. Prioritize human connection

The future of work isn't about where we work—it's about how we work. Master these principles, and you'll thrive in any environment.

---

What's your #1 remote work productivity tip? Share in the comments! 👇

#RemoteWork #Productivity #FutureOfWork #WorkFromHome
```

---

### Example 4: Email Chain Generation

**Input:**
```json
{
  "query": "Create a nurture sequence for a new SaaS product launch",
  "source_content": "We're launching TaskFlow, a project management tool designed for remote teams. Key features include real-time collaboration, AI-powered task prioritization, and seamless integrations with popular tools. Early access pricing: $29/month (regular $49/month)...",
  "content_type": "email_chain"
}
```

**Output:**
```
=== EMAIL 1: Introduction (Day 1) ===

Subject: You're in! Early access to TaskFlow starts now 🚀

Hi [First Name],

Welcome to the TaskFlow early access program!

You're among the first 500 people to experience the project management tool that's designed specifically for remote teams.

Here's what makes TaskFlow different:

✅ Real-time collaboration (no more version conflicts)
✅ AI-powered task prioritization (focus on what matters)
✅ Seamless integrations (works with tools you already use)

As an early adopter, you're getting:
• 40% off ($29/month instead of $49)
• Priority support
• Direct line to our product team

[CTA Button: Start Your Free Trial]

See you inside,
[Your Name]

---

=== EMAIL 2: Value Demonstration (Day 3) ===

Subject: How TaskFlow saved our team 10 hours/week

Hi [First Name],

Quick question: How much time does your team waste on:

• Searching for files?
• Figuring out task priorities?
• Switching between tools?

Our beta users reported saving an average of 10 hours per week. Here's how...

[Email continues with case study and specific examples]

---

=== EMAIL 3: Urgency + Social Proof (Day 7) ===

Subject: Only 48 hours left for early access pricing

Hi [First Name],

I wanted to give you a heads up:

Early access pricing ($29/month) ends in 48 hours.

After that, TaskFlow goes to regular pricing at $49/month.

Here's what other early adopters are saying:

"TaskFlow transformed how our remote team collaborates. We're never going back." - Sarah K., Product Manager

"The AI prioritization alone is worth the price. It's like having a project manager on autopilot." - Mike R., Startup Founder

Don't miss out on 40% lifetime savings.

[CTA Button: Lock In Your Early Access Price]

Questions? Just hit reply—I read every email.

[Your Name]

P.S. Still on the fence? Book a 15-minute demo with our team: [Calendar Link]
```

---

## 📊 Additional Features

### Caching & Performance
- Identical requests are served from cache (instant response)
- Cache invalidation based on content changes
- Significant cost savings on repeated queries

### Session Management
- Each user gets a unique session ID
- Track query history and usage patterns
- Support for concurrent users

### Error Handling
- Graceful degradation on API failures
- Detailed error messages for debugging
- Automatic retry logic for transient failures

### Monitoring & Analytics
- Query performance tracking
- Token usage monitoring
- Success/failure rate analytics

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🙏 Acknowledgments

- Built with [LangGraph](https://github.com/langchain-ai/langgraph) for multi-agent orchestration
- Powered by [OpenRouter](https://openrouter.ai/) for flexible LLM access
- UI inspired by modern content creation tools

---

## 📞 Support

For issues, questions, or feedback:
- Open an issue on GitHub
- Email: farazpf12@gmail.com

---

**Made with ❤️ for content creators everywhere**