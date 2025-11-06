from pydantic import BaseModel
from datetime import datetime


class ArticleOut(BaseModel):
    id: str
    source: str
    title: str
    url: str
    content: str | None = None
    author: str | None = None
    scraped_at: datetime

    class Config:
        from_attributes = True


class ArticleList(BaseModel):
    articles: list[ArticleOut]
    total: int


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    source: str | None = None  # e.g., "wikipedia", "gutenberg"


class SearchResult(BaseModel):
    id: str
    title: str
    url: str
    source: str
    score: float
    snippet: str