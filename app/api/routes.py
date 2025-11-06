from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
# Import both models
from app.models import Article, Book, get_db
from app.schemas import ArticleOut, ArticleList, SearchRequest, SearchResult
from app.services.embeddings import search_articles
# Import the new RAG service
from app.services.rag import rag_search

router = APIRouter()


@router.get("/articles", response_model=ArticleList)
async def list_articles(
        page: int = Query(1, ge=1),
        page_size: int = Query(10, ge=1, le=50),
        db: Session = Depends(get_db)
):
    """List all articles with pagination"""
    total = db.query(Article).count()
    articles = db.query(Article).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return ArticleList(
        articles=[ArticleOut.from_orm(a) for a in articles],
        total=total
    )


@router.get("/articles/{article_id}", response_model=ArticleOut)
async def get_article(article_id: str, db: Session = Depends(get_db)):
    """Get single article"""
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        # Check books as a fallback
        book = db.query(Book).filter(Book.id == article_id).first()
        if not book:
            raise HTTPException(status_code=404, detail="Item not found")
        return ArticleOut.from_orm(book)  # Use same schema
    return ArticleOut.from_orm(article)


# --- UPDATE THIS ENDPOINT ---
@router.post("/search", response_model=list[SearchResult])
async def search(req: SearchRequest):
    """Search articles by similarity, with optional source filter."""
    results = await search_articles(
        req.query,
        top_k=req.top_k,
        source=req.source  # <-- Pass the source
    )
    return [SearchResult(**r) for r in results]


@router.get("/stats")
async def stats(db: Session = Depends(get_db)):
    """Get statistics"""
    total_articles = db.query(Article).count()
    total_books = db.query(Book).count()

    by_source = {}

    # Get all distinct sources from both tables
    article_sources = db.query(Article.source).distinct().all()
    book_sources = db.query(Book.source).distinct().all()

    all_sources = set([s[0] for s in article_sources] + [s[0] for s in book_sources])

    for source in all_sources:
        count_a = db.query(Article).filter(Article.source == source).count()
        count_b = db.query(Book).filter(Book.source == source).count()
        by_source[source] = count_a + count_b

    return {
        "total_items": total_articles + total_books,
        "total_articles": total_articles,
        "total_books": total_books,
        "by_source": by_source
    }


@router.get("/health")
async def health():
    """Health check"""
    return {"status": "ok"}


@router.post("/rag-search")
async def rag_search_endpoint(
        req: SearchRequest
):
    """RAG-powered search with AI generation, with optional source filter."""

    result = await rag_search(
        req.query,
        source=req.source  # <-- Pass the source
    )

    return {
        "query": result["query"],
        "answer": result["answer"],
        "sources": result["sources"],
        "confidence": result["confidence"]
    }