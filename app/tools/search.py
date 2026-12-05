from tavily import TavilyClient

from app import config


def web_search(query: str, max_results: int | None = None) -> list[dict]:
    """Search the web with Tavily. Returns [{title, url, content}]."""
    if not config.TAVILY_API_KEY:
        raise RuntimeError("TAVILY_API_KEY is not set")
    client = TavilyClient(api_key=config.TAVILY_API_KEY)
    data = client.search(query=query, max_results=max_results or config.MAX_RESULTS_PER_QUERY)
    return [
        {"title": r.get("title") or r["url"], "url": r["url"], "content": r.get("content", "")}
        for r in data.get("results", [])
        if r.get("url")
    ]
