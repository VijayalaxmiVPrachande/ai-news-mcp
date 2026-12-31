import os
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors
from jinja2 import Template
from pydantic import BaseModel

from db import connect
from server import get_latest_news
from sources import get_papers, get_repos, get_products

DAYS = 14
HERE = Path(__file__).parent
load_dotenv(HERE / ".env")


class Story(BaseModel):
    id: int
    headline: str
    summary: str
    why_it_matters: str


class Newsletter(BaseModel):
    introduction: str
    big_story: Story
    quick_updates: list[Story]
    learning_title: str
    learning_text: str
    learning_code: str
    closing_note: str


def read_list(filename: str) -> list[dict]:
    """Each line: title | summary | link"""
    path = HERE / filename
    if not path.exists():
        return []
    items = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) == 3:
            items.append(dict(zip(["title", "summary", "link"], parts)))
    return items


get_latest_news(DAYS)

since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
with closing(connect()) as con:
    rows = con.execute(
        "SELECT title, source, summary, link FROM news "
        "WHERE date >= ? ORDER BY date DESC", (since,)).fetchall()
if not rows:
    raise SystemExit("No recent news. Increase DAYS.")

links = [row[3] for row in rows]
news = "\n".join(f"[{i}] {title} ({source}): {summary or ''}"
                 for i, (title, source, summary, _) in enumerate(rows))

prompt = f"""Write a weekly AI newsletter for tech people: IT and engineering
students, graduates, developers and others who want to grow their AI knowledge.
Write mainly for them. Use clear, simple English and explain each technical
term in a few words, so a non-IT reader can also follow the main idea.

Cover the whole world of AI: new models and tools, products, companies,
research, chips and hardware, robotics, safety, laws, jobs and real-world uses.
Do not focus on one topic such as RAG, MCP or machine learning.
Choose the biggest story and 5 to 8 quick updates on different areas.
Do not repeat a story.
For news, use only the facts below. id is the number in brackets.
In why_it_matters, say what a tech person should learn, try or watch.
In the learning corner, explain one AI concept from this week's news with a
simple example, using general knowledge. Add a short Python example in
learning_code only if it helps, otherwise leave it empty.
In closing_note, sum up the week and name a topic to watch.
Start the introduction with "Welcome to this week's AI newsletter for tech
readers!" Do not call the readers students.
{news}"""

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
for attempt in range(1, 5):
    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
            contents=prompt,
            config={"response_mime_type": "application/json",
                    "response_schema": Newsletter})
        break
    except errors.ServerError:
        if attempt == 4:
            raise
        print("Gemini is busy. Retrying...")
        time.sleep(attempt * 20)

template = Template((HERE / "template.html").read_text(encoding="utf-8"),
                    autoescape=True)
page = template.render(
    n=response.parsed, links=links,
    papers=get_papers(), repos=get_repos(),
    products=get_products() or read_list("products.txt"), tweets=read_list("tweets.txt"),
    today=f"{datetime.now():%d %B %Y}")
(HERE / "newsletter.html").write_text(page, encoding="utf-8")
print("Created newsletter.html")