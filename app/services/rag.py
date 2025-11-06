import os
from app.services.embeddings import search_articles
from langchain_openai import ChatOpenAI

# --- Load .env file ---
from dotenv import load_dotenv

load_dotenv()

# Try to use OpenAI, fall back to simple text generation
try:
    llm = ChatOpenAI(
        model="gpt-3.5-turbo",
        temperature=0.7,
        openai_api_key=os.getenv("OPENAI_API_KEY")
    )
    HAS_LLM = True
    print("✅ OpenAI LLM models loaded successfully.")

except Exception as e:
    HAS_LLM = False
    print("---------------------------------------------------------------")
    print(f"⚠️ ERROR: Could not initialize OpenAI. Using fallback mode.")
    print(f"   Details: {e}")
    print("---------------------------------------------------------------")


# --- ADD 'source' PARAMETER ---
async def rag_search(query: str, source: str | None = None) -> dict:
    """Search + AI generation using only vector store"""

    # Step 1: Find similar documents (articles or books)
    # --- PASS 'source' TO THE SEARCH ---
    search_results = await search_articles(query, top_k=3, source=source)

    if not search_results:
        return {
            "query": query,
            "answer": "No documents found that could answer your query (with the specified filter).",
            "sources": [],
            "confidence": 0.0
        }

    # Step 2: Create the context for the LLM
    # We use the 'snippet' from the search results, no SQL needed!
    context = "\n---\n".join([
        f"Source: {result['source'].upper()} - {result['title']}\nURL: {result['url']}\nContent Snippet: {result['snippet']}\n"
        for result in search_results
    ])

    answer = "Could not generate an AI answer."

    # Step 3: Generate answer (if key is set)
    if HAS_LLM:
        prompt = f"""
        You are a helpful AI assistant. Answer the user's QUESTION using only the provided snippets of context (ARTICLES).
        If the context does not contain the answer, state that.
        Be concise (2-3 sentences) and cite your sources by referencing their URL.

        ARTICLES:
        {context}
        ---
        QUESTION: {query}

        ANSWER:
        """

        try:
            response = llm.invoke(prompt)
            answer = response.content if hasattr(response, 'content') else str(response)
        except Exception as e:
            answer = f"Error during AI generation: {str(e)}"

    # Fallback: If no OpenAI key, just summarize the top hit.
    else:
        top_result = search_results[0]
        answer = f"""
        OpenAI key not configured or invalid. Using fallback summary.

        Based on the top result ({top_result['title']}):
        {top_result['snippet']}...

        (Source: {top_result['url']})
        """

    return {
        "query": query,
        "answer": answer,
        "sources": [
            {
                "title": s["title"],
                "url": s["url"],
                "source": s["source"],
                "similarity": s.get("score", 0.0)
            }
            for s in search_results
        ],
        "confidence": search_results[0].get("score", 0.0) if search_results else 0.0
    }