"""web_search handler — keyword search or URL fetch."""
import sys, json, os, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))


async def handler(query: str = "", url: str = "", extract: str = "text", **kwargs) -> dict:
    """Search web by query keyword OR fetch a specific URL."""
    try:
        import httpx
    except ImportError:
        return {"error": "httpx not installed"}

    if query and not url:
        # Use DuckDuckGo Lite for search (no API key needed)
        search_url = f"https://lite.duckduckgo.com/lite/?q={query}"
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(search_url, headers={"User-Agent": "Clawvest/1.0"})
                resp.raise_for_status()
                html = resp.text
        except Exception as e:
            return {"error": f"Search failed: {str(e)}"}

        # Extract search result snippets
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            results = []
            for row in soup.select("table tbody tr"):
                link = row.select_one("a")
                desc = row.select_one("td.result-snippet")
                if link:
                    results.append({
                        "title": link.get_text(strip=True),
                        "url": link.get("href", ""),
                        "snippet": desc.get_text(strip=True)[:200] if desc else "",
                    })
            if results:
                return {"status": "ok", "query": query, "source": "DuckDuckGo", "results": results[:10]}
        except ImportError:
            pass

        # Fallback: extract text from search page
        text = re.sub(r'<[^>]+>', ' ', html)
        text = re.sub(r'\s+', ' ', text).strip()
        return {"status": "ok", "query": query, "text": text[:3000]}

    elif url:
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(url, headers={"User-Agent": "Clawvest/1.0"})
                resp.raise_for_status()
                html = resp.text
        except Exception as e:
            return {"error": f"Failed to fetch URL: {str(e)}"}

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            if extract == "title":
                return {"status": "ok", "title": soup.title.string if soup.title else "", "url": url}
            else:
                text = soup.get_text(separator="\n", strip=True)
                lines = [l.strip() for l in text.split("\n") if l.strip()]
                return {"status": "ok", "text": "\n".join(lines[:200]), "url": url, "length": len(lines)}
        except ImportError:
            text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r'<[^>]+>', ' ', text)
            text = re.sub(r'\s+', ' ', text).strip()
            return {"status": "ok", "text": text[:3000], "url": url}

    else:
        return {"error": "Provide either query or url parameter"}
