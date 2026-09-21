import requests


def search_stackoverflow(query: str, tag: str = "") -> str:
    """Search real Stack Overflow questions. Returns top 3 titles + scores + links."""
    params = {
        "order": "desc",
        "sort": "relevance",
        "intitle": query,
        "site": "stackoverflow",
        "pagesize": 3,
    }
    if tag:
        params["tagged"] = tag

    resp = requests.get("https://api.stackexchange.com/2.3/search", params=params, timeout=10)
    resp.raise_for_status()
    items = resp.json().get("items", [])

    if not items:
        return "No relevant Stack Overflow results found."

    lines = [f"- {item['title']} (score {item['score']}) — {item['link']}" for item in items]
    return "\n".join(lines)
