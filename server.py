import html
import re
from datetime import datetime, timedelta, timezone

import feedparser
import httpx
from mcp.server import MCPServer

from db import save_items, search

FEEDS = {
    "Hugging Face": "https://huggingface.co/blog/feed.xml",
    "OpenAI": "https://openai.com/news/rss.xml",
    "Google DeepMind": "https://deepmind.google/blog/rss.xml",
    "Google Research": "https://research.google/blog/rss/",
    "AWS Machine Learning": "https://aws.amazon.com/blogs/machine-learning/feed/",
    "Simon Willison": "https://simonwillison.net/atom/everything/",
    "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
    "MIT News AI": "https://news.mit.edu/rss/topic/artificial-intelligence2",
}

mcp = MCPServer("ai-news")


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html.unescape(text))
    return " ".join(text.split())[:300]


def fetch_feed(source: str, url: str, cutoff: datetime, limit: int) -> list[dict]:
    response = httpx.get(url, timeout=20, follow_redirects=True)
    response.raise_for_status()

    items = []
    for entry in feedparser.parse(response.content).entries:
        date = entry.get("published_parsed")
        if not date:
            continue
        published = datetime(*date[:6], tzinfo=timezone.utc)
        if published >= cutoff:
            items.append({"source": source, "date": published,
                          "title": entry.title, "link": entry.link,
                          "summary": clean(entry.get("summary", ""))})

    items.sort(key=lambda item: item["date"], reverse=True)
    return items[:limit]


@mcp.tool()
def get_latest_news(days: int = 7, per_source: int = 5) -> str:
    """Get recent AI news from lab, research, developer and tech news feeds.

    days: how far back to look. per_source: maximum posts from each source.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    items, failed = [], []

    for source, url in FEEDS.items():
        try:
            items += fetch_feed(source, url, cutoff, per_source)
        except httpx.HTTPError:
            failed.append(source)

    new_count = save_items(items)

    items.sort(key=lambda item: item["date"], reverse=True)
    lines = [f"{i['date']:%d %b} | {i['source']} | {i['title']}\n"
             f"{i['summary']}\n{i['link']}" for i in items]
    if failed:
        lines.append("Could not load: " + ", ".join(failed))

    news = "\n\n".join(lines) or "No news found for this period."
    return f"{new_count} new items saved.\n\n{news}"


@mcp.tool()
def search_news(word: str) -> str:
    """Search saved AI news by a word in the title or summary."""
    rows = search(word)
    return "\n\n".join(
        f"{date[:10]} | {source} | {title}\n{link}"
        for date, source, title, link in rows
    ) or "Nothing found."


if __name__ == "__main__":
    mcp.run()