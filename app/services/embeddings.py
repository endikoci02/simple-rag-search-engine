from sentence_transformers import SentenceTransformer
import chromadb
from sqlalchemy.orm import Session
# --- 1. Import BOTH models and SessionLocal ---
from app.models import Article, Book, SessionLocal

# Use free HuggingFace model (no API key needed)
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# Vector DB (saved to disk)
chroma_client = chromadb.PersistentClient(path="./chroma_db")
# --- 2. Use a new collection name for this unified data ---
collection = chroma_client.get_or_create_collection("articles_and_books")


async def embed_model(db: Session, model_class):
    """
    Generic function to embed items from a specific model
    (e.g., Article or Book)
    """
    print(f"Querying all items from '{model_class.__tablename__}' table...")
    # Get all items from this table
    items = db.query(model_class).all()
    item_count = 0
    new_items_added = 0

    if not items:
        print(f"No items found in '{model_class.__tablename__}'.")
        return 0

    # --- 3. Check which IDs are already in Chroma ---
    # This prevents re-embedding everything every time
    try:
        existing_ids = set(collection.get(where={"model_type": model_class.__tablename__})['ids'])
        print(f"Found {len(existing_ids)} existing embeddings for '{model_class.__tablename__}'.")
    except Exception:
        existing_ids = set()
        print("No existing embeddings found, starting fresh.")

    for item in items:
        try:
            # --- 4. Skip if this ID is already embedded ---
            if item.id in existing_ids:
                item_count += 1
                continue

            # Create embedding text
            text = f"{item.title}\n{item.content}"
            embedding = embedding_model.encode(text)

            # Store in Chroma
            collection.add(
                ids=[item.id],  # Use the item's UUID
                embeddings=[embedding.tolist()],
                metadatas={
                    "title": item.title,
                    "source": item.source,
                    "url": item.url,
                    "model_type": model_class.__tablename__  # Track if it's an 'article' or 'book'
                },
                documents=[text[:500]]  # Store a snippet
            )
            item_count += 1
            new_items_added += 1

        except Exception as e:
            if "ID already exists" in str(e):
                continue  # Already handled, safe to ignore
            print(f"Error embedding {item.id}: {e}")

    print(f"✓ Added {new_items_added} new items from '{model_class.__tablename__}'.")
    return item_count


async def embed_all_items(db: Session):
    """Embed all unembedded items from all tables"""
    print("--- Syncing Articles ---")
    article_count = await embed_model(db, Article)
    print(f"✓ Total articles synced: {article_count}")

    print("\n--- Syncing Books ---")
    book_count = await embed_model(db, Book)
    print(f"✓ Total books synced: {book_count}")

    print(f"\n✓ Total items in vector store: {article_count + book_count}")


# --- THIS FUNCTION IS THE ONE TO CHANGE ---

async def search_articles(query: str, top_k: int = 5, source: str | None = None) -> list:
    """Search by semantic similarity across all items, with an optional source filter."""

    query_embedding = embedding_model.encode(query)

    # --- THIS IS THE NEW FILTERING LOGIC ---
    # Build a where filter if a source is provided
    where_filter = {}
    if source:
        # We stored the source (e.g., "gutenberg") in the 'source' metadata field
        where_filter = {"source": source}
        # --- END NEW LOGIC ---

    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=top_k,
        where=where_filter if where_filter else None  # Apply the filter!
    )

    formatted = []
    if results["ids"]:
        for i, doc_id in enumerate(results["ids"][0]):
            metadata = results["metadatas"][0][i]
            formatted.append({
                "id": doc_id,
                "title": metadata.get("title", ""),
                "url": metadata.get("url", ""),
                "source": metadata.get("source", ""),
                "score": float(results["distances"][0][i]) if results.get("distances") else 0,
                "snippet": results["documents"][0][i][:200]
            })

    return formatted


# --- 5. Make sure this calls the new `embed_all_items` function ---
if __name__ == "__main__":
    import asyncio

    db = SessionLocal()
    # This will now embed both articles and books
    asyncio.run(embed_all_items(db))