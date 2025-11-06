# Save this file as: app/scrapers/books.py

import re
import html
import httpx  # using httpx for asynchronous requests
import asyncio
from datetime import datetime, timezone


class BookScraper:


    def __init__(self):
        self.base_url = "https://www.gutenberg.org"
        self.top_url = "https://www.gutenberg.org/browse/scores/top"

    async def fetch(self, limit=10):

        urls_to_crawl = set()

        # We need an async client to make async requests
        async with httpx.AsyncClient() as client:

            # 1. First, get the main "top" page to find all the book URLs
            try:
                print(f"Fetching top 100 list from {self.top_url}...")
                response = await client.get(self.top_url)
                response.raise_for_status()  # Raise an error if the request failed

                # Find all book links, up to the limit
                for match in re.finditer(r'href="(/ebooks/\d+)"', response.text, re.DOTALL | re.IGNORECASE):
                    if len(urls_to_crawl) >= limit:
                        break
                    urls_to_crawl.add(self.base_url + match.group(1))

                print(f"Found {len(urls_to_crawl)} book URLs to scrape.")

            except Exception as e:
                print(f"✗ Failed to fetch top URL list: {e}")
                return []  # Return an empty list if we can't get the links

            # 2. Now, create a list of tasks to scrape each book page concurrently
            tasks = []
            for url in urls_to_crawl:
                tasks.append(self.fetch_book_details(client, url))

            # Run all tasks in parallel
            scraped_data = await asyncio.gather(*tasks)

            # Filter out any 'None' results from failed scrapes
            results = [item for item in scraped_data if item is not None]
            print(f"✓ Successfully scraped details for {len(results)} books.")
            return results

    async def fetch_book_details(self, client: httpx.AsyncClient, url: str):

        try:
            response = await client.get(url)
            response.raise_for_status()
            html_text = response.text

            # Prepare data dictionary with defaults
            data = {
                "url": url,
                "source": "gutenberg",
                "scraped_at": datetime.now(timezone.utc),  # Use aware datetime
                "title": None,
                "content": None,
                "author": None
            }

            title_pattern = re.search(r'id="book_title[^>]+>(.*?)</h1', html_text, re.DOTALL | re.IGNORECASE)
            if title_pattern:
                data["title"] = title_pattern.group(1).strip()

            content_pattern = re.search(r'class="summary-text-container[^>]+>(.*?)<label[^>]+class="showless">',
                                        html_text, re.DOTALL | re.IGNORECASE)
            if content_pattern:
                html_snippet = content_pattern.group(1)
                tag_cleaner = re.compile(r'<[^>]+>')
                content = re.sub(tag_cleaner, ' ', html_snippet)
                content = html.unescape(content)
                data["content"] = ' '.join(content.split())

            author_pattern = re.search(r'itemprop="creator[^>]+>(.*?)</', html_text, re.DOTALL | re.IGNORECASE)
            if author_pattern:
                # clean the author snippet, as it can contain HTML
                html_snippet = author_pattern.group(1)
                tag_cleaner = re.compile(r'<[^>]+>')
                author = re.sub(tag_cleaner, ' ', html_snippet)
                author = html.unescape(author)
                data["author"] = ' '.join(author.split()).strip()

            # Only return data if we found a title
            if data["title"]:
                return data
            else:
                print(f"Could not find title for {url}")
                return None

        except Exception as e:
            print(f"✗ Error scraping {url}: {e}")
            return None