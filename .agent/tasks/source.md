Task: Source Module (News)
Goal: Fetch educational news articles from RSS feeds.

Requirements:
- Input: RSS feed URLs (e.g., VNExpress or Tuổi Trẻ Education section).
- Output format:
```json
{
    "id": "...",
    "title": "...",
    "summary": "...",
    "url": "...",
    "source": "...",
    "published_at": "..."
}
```
- Exclude HTML tags.
- Output a list of candidate items.
- Must not use heavy scraping frameworks like Scrapy if `feedparser` and `requests` are enough.
