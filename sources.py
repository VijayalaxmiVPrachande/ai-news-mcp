from datetime import datetime, timedelta, timezone

import feedparser
import httpx
import os


def get_papers() -> list[dict]:
    try:
        r = httpx.get("https://export.arxiv.org/api/query", timeout=30, params={
            "search_query": 'cat:cs.CL AND all:"retrieval augmented generation"',
            "sortBy": "submittedDate", "sortOrder": "descending",
            "max_results": 3})
        r.raise_for_status()
    except httpx.HTTPError as error:
        print("arXiv failed:", error)
        return []
    return [{"title": " ".join(e.title.split()),
             "summary": " ".join(e.summary.split())[:250] + "...",
             "link": e.link.replace("/abs/", "/pdf/")}
            for e in feedparser.parse(r.content).entries]


def get_repos() -> list[dict]:
    since = datetime.now(timezone.utc) - timedelta(days=14)
    try:
        r = httpx.get("https://api.github.com/search/repositories", timeout=30,
                      params={"q": f"topic:llm stars:>50 created:>{since:%Y-%m-%d}",
                              "sort": "stars", "per_page": 3})
        r.raise_for_status()
    except httpx.HTTPError as error:
        print("GitHub failed:", error)
        return []
    return [{"title": x["full_name"],
             "summary": x["description"] or "No description.",
             "link": x["html_url"]}
            for x in r.json()["items"]]

def get_products() -> list[dict]:
    token = os.getenv("PRODUCTHUNT_TOKEN")
    if not token:
        return []
    since = datetime.now(timezone.utc) - timedelta(days=7)
    query = """query($since: DateTime) {
      posts(first: 3, order: VOTES, topic: "artificial-intelligence",
            postedAfter: $since) {
        edges { node { name tagline url } }
      }
    }"""
    try:
        r = httpx.post("https://api.producthunt.com/v2/api/graphql",
                       timeout=30,
                       headers={"Authorization": f"Bearer {token}"},
                       json={"query": query,
                             "variables": {"since": since.isoformat()}})
        r.raise_for_status()
        edges = r.json()["data"]["posts"]["edges"]
    except (httpx.HTTPError, KeyError, TypeError) as error:
        print("Product Hunt failed:", error)
        return []
    return [{"title": e["node"]["name"], "summary": e["node"]["tagline"],
             "link": e["node"]["url"]} for e in edges]