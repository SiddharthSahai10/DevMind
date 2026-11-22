from datetime import datetime, timezone

import requests
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("devmind-search")


@mcp.tool()
def search_stackoverflow(query: str, tag: str = "") -> list[dict]:
    """Search real Stack Overflow questions. Returns the top 3 with title, score, link and creation date."""
    params = {"order": "desc", "sort": "relevance", "intitle": query, "site": "stackoverflow", "pagesize": 3}
    if tag:
        params["tagged"] = tag
    resp = requests.get("https://api.stackexchange.com/2.3/search", params=params, timeout=10)
    resp.raise_for_status()
    return [
        {"title": i["title"], "score": i["score"], "link": i["link"],
         "created": datetime.fromtimestamp(i["creation_date"], timezone.utc).date().isoformat()}
        for i in resp.json()["items"]
    ]


@mcp.tool()
def check_package_version(package: str) -> dict[str, str | bool]:
    """Latest PyPI version of a package, and the date its current release series first shipped."""
    resp = requests.get(f"https://pypi.org/pypi/{package}/json", timeout=10)
    if resp.status_code == 404:
        return {"package": package, "found": False}
    resp.raise_for_status()
    data = resp.json()
    latest = data["info"]["version"]
    # A "series" is where breaking changes land: the major version, or major.minor while still 0.x.
    series = latest.split(".")[0] if not latest.startswith("0.") else ".".join(latest.split(".")[:2])
    dates = [files[0]["upload_time_iso_8601"][:10] for v, files in data["releases"].items()
             if files and (v == series or v.startswith(series + "."))]
    return {"package": package, "found": True, "latest": latest, "series": series, "series_since": min(dates)}


if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8001)
