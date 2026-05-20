from fastapi import FastAPI, Body
import requests
import xml.etree.ElementTree as ET
from datetime import datetime

app = FastAPI(title="MCP Tool Server", version="1.0")


# =====================================================
# STATUS
# =====================================================
@app.get("/")
def home():
    return {
        "status": "MCP Agent Server Running",
        "time": str(datetime.utcnow())
    }


# =====================================================
# TOOL REGISTRY (IMPORTANT FOR AGENTS)
# =====================================================
@app.get("/tools")
def list_tools():
    return {
        "tools": [
            {
                "name": "reddit_fetch",
                "description": "Fetch latest posts from r/artificial subreddit",
                "input": {},
            },
            {
                "name": "arxiv_search",
                "description": "Search arXiv papers by query",
                "input": {
                    "query": "string",
                    "max_results": "int"
                }
            }
        ]
    }


# =====================================================
# TOOL EXECUTOR (MAIN MCP ENTRY POINT)
# =====================================================
@app.post("/call")
def call_tool(payload: dict = Body(...)):
    tool = payload.get("tool")
    args = payload.get("args", {})

    if tool == "reddit_fetch":
        return reddit_fetch()

    if tool == "arxiv_search":
        query = args.get("query", "ai")
        max_results = args.get("max_results", 5)
        return arxiv_search(query, max_results)

    return {
        "error": "Unknown tool",
        "available_tools": ["reddit_fetch", "arxiv_search"]
    }


# =====================================================
# TOOL 1: REDDIT
# =====================================================
def reddit_fetch():
    url = "https://www.reddit.com/r/artificial.json?limit=5"

    headers = {
        "User-Agent": "MCP-Agent-Server"
    }

    res = requests.get(url, headers=headers)
    data = res.json()

    posts = []

    for child in data["data"]["children"]:
        p = child["data"]

        posts.append({
            "title": p.get("title"),
            "author": p.get("author"),
            "upvotes": p.get("ups"),
            "comments": p.get("num_comments"),
            "url": p.get("url")
        })

    return {
        "tool": "reddit_fetch",
        "count": len(posts),
        "data": posts
    }


# =====================================================
# TOOL 2: ARXIV
# =====================================================
def arxiv_search(query: str, max_results: int):
    url = f"http://export.arxiv.org/api/query?search_query=all:{query}&start=0&max_results={max_results}"

    res = requests.get(url)
    root = ET.fromstring(res.content)

    ns = {"atom": "http://www.w3.org/2005/Atom"}

    results = []

    for entry in root.findall("atom:entry", ns):
        title = entry.find("atom:title", ns).text
        summary = entry.find("atom:summary", ns).text
        link = entry.find("atom:id", ns).text

        results.append({
            "title": title.strip(),
            "summary": summary.strip()[:300],
            "link": link
        })

    return {
        "tool": "arxiv_search",
        "query": query,
        "count": len(results),
        "data": results
    }