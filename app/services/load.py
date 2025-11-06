from sqlalchemy.orm import Session
from app.models import Article, Book  # Import both models
from app.scrapers.wikipedia import WikipediaScraper
from app.scrapers.blogs import DevtoScraper
from app.scrapers.reddit import RedditScraper
from app.scrapers.books import BookScraper  # Import the new scraper


async def scrape_and_load(db: Session):


    # Add the new scraper to the list
    scrapers = [
        (WikipediaScraper(), Article),  # (scraper_instance, model_to_save)
        (DevtoScraper(), Article),
        (RedditScraper(), Article),
        (BookScraper(), Book)  # Add the new scraper and its model
    ]

    for scraper, model in scrapers:
        print(f"Running {scraper.__class__.__name__}...")

        try:
            items = await scraper.fetch(limit=100)  # Set a limit

            for item in items:
                # Check if URL already exists in the correct table
                existing = db.query(model).filter(
                    model.url == item["url"]
                ).first()

                if not existing:
                    # Create an instance of the correct model (Article or Book)
                    db_item = model(**item)
                    db.add(db_item)

            db.commit()
            print(f"✓ Loaded {len(items)} items into '{model.__tablename__}'")

        except Exception as e:
            db.rollback()
            print(f"✗ Error during {scraper.__class__.__name__}: {e}")


# Quick load script
if __name__ == "__main__":
    import asyncio
    from app.models import SessionLocal, Article, Book  # Import models

    db = SessionLocal()
    asyncio.run(scrape_and_load(db))

    # Count both tables
    article_count = db.query(Article).count()
    book_count = db.query(Book).count()
    print(f"✓ Total articles: {article_count}")
    print(f"✓ Total books: {book_count}")
    print(f"✓ Total items: {article_count + book_count}")