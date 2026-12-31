# AI News MCP Server and Weekly Newsletter

An MCP server that lets Claude Desktop fetch and search AI news, plus a script
that builds a weekly AI newsletter for tech readers.

**Read the latest issue:** https://vijayalaxmivprachande.github.io/ai-news-mcp/

## Features
- MCP tools: `get_latest_news` and `search_news`
- News from several public feeds, saved in SQLite
- Summaries written by Gemini
- Research papers, GitHub repos and AI products
- Published weekly with GitHub Actions and GitHub Pages

## How it works
News feeds → SQLite → MCP server → Claude Desktop
News feeds → SQLite → Gemini → HTML newsletter

## Run it locally
```
git clone https://github.com/VijayalaxmiVPrachande/ai-news-mcp.git
cd ai-news-mcp
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Create `.env` with `GEMINI_API_KEY=your_key`
(`PRODUCTHUNT_TOKEN` is optional), then run `python newsletter.py`.

## Note
Summaries are AI-generated. Check the source links.