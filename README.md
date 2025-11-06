Simple RAG Search Engine

A semantic search engine that scrapes websites and books, lets you ask AI questions, and filters by source.

Quick Start

1. Setup (with Conda)

This project uses Conda to manage complex AI dependencies.

# Create and activate a conda environment
conda create -n rag python=3.11 -y
conda activate rag

# Install all requirements
pip install -r requirements.txt


2. Scrape All Content

Run the load script to scrape articles (Wikipedia, Dev.to, Reddit) and books (Gutenberg) and save them to the SQL database.

python -m app.services.load


3. Embed All Content

Run the embedding script to read all items from the SQL database, create vector embeddings, and save them in the chroma_db vector store.

python -m app.services.embeddings


4. Run Server

uvicorn app.main:app --reload


Open: http://localhost:8000/docs

API Endpoints

Browse

GET /articles - List all articles.

GET /books - List all books.

GET /articles/{id} - Get single article.

GET /stats - Statistics on all content.

Search (with Filtering)

POST /search - Semantic search.

POST /rag-search - Search with AI-generated answers.

Search Body (JSON):

{
    "query": "Your search query",
    "top_k": 3,
    "source": "gutenberg" 
}


source (optional): Filter results to a specific source.

Valid values: wikipedia, devto, reddit, gutenberg

Health

GET /health - Health check

Examples (PowerShell)

All examples use Invoke-RestMethod, as curl aliases can cause issues in PowerShell.

Example 1: Standard RAG Search

(Searches all content)

Invoke-RestMethod -Method POST -Uri "http://localhost:8000/rag-search" `
  -Body '{"query":"What is machine learning?"}' `
  -ContentType "application/json"


Example 2: Filtered RAG Search

(Searches only books for "Frankenstein")

Invoke-RestMethod -Method POST -Uri "http://localhost:8000/rag-search" `
  -Body '{"query":"Who is Victor Frankenstein?", "source": "gutenberg"}' `
  -ContentType "application/json"


Example 3: Filtered Semantic Search

(Finds articles only from Wikipedia)

Invoke-RestMethod -Method POST -Uri "http://localhost:8000/search" `
  -Body '{"query":"What is Python?", "source": "wikipedia"}' `
  -ContentType "application/json"


Data Sources

Wikipedia: AI and tech articles

Dev.to: Python and web development posts

Reddit: Community discussions

Project Gutenberg: Classic literature

Optional: Enable OpenAI

To get LLM-powered answers, your .env file must be in the project root.
(See .env.example)

Get an OpenAI API key: https://platform.openai.com/api-keys

Create .env file in the root directory:

OPENAI_API_KEY=sk-...


Restart server.

Without it, /rag-search works in "fallback mode" and returns summaries.

Testing

pytest tests/ -v


Project Structure

simple-rag/
├── app/
│   ├── api/
│   │   └── routes.py
│   ├── scrapers/
│   │   ├── wikipedia.py
│   │   ├── blogs.py
│   │   ├── reddit.py
│   │   └── books.py          <-- NEW
│   ├── services/
│   │   ├── load.py
│   │   ├── embeddings.py
│   │   └── rag.py
│   ├── models.py
│   ├── schemas.py
│   └── main.py
├── tests/
│   └── test_api.py
├── .env.example              <-- NEW
├── .gitignore                <-- NEW
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── README.md
├── articles.db               (auto-created, git-ignored)
└── chroma_db/                (auto-created, git-ignored)
