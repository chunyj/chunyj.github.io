"""Use only one labeled source at a time. Never overwrite good metrics on a failed request."""
import datetime
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path


def metrics(data, google):
    if google:
        table = data["cited_by"]["table"]
        values = {k: v["all"] for row in table for k, v in row.items()}
        result = {"source": "Google Scholar", "citations": values["citations"],
                  "h_index": values["h_index"], "i10_index": values["i10_index"],
                  "url": "https://scholar.google.com/citations?user=5xF9k-4AAAAJ"}
    else:
        if str(data["authorId"]) != "2350512621":
            raise ValueError("Unexpected author")
        result = {"source": "Semantic Scholar", "citations": data["citationCount"],
                  "h_index": data["hIndex"],
                  "url": "https://www.semanticscholar.org/author/2350512621"}
    for key in ("citations", "h_index", "i10_index"):
        n = result.get(key, 0)
        if type(n) is not int or n < 0:
            raise ValueError("Invalid counts")
    if result["citations"] < max(result["h_index"] ** 2, 10 * result.get("i10_index", 0)):
        raise ValueError("Inconsistent counts")
    return result


def main():
    key = os.getenv("SERPAPI_KEY")
    dest = Path("_data/research_metrics.json")
    old = json.loads(dest.read_text()) if dest.exists() else {}
    if key:
        url = "https://serpapi.com/search.json?" + urllib.parse.urlencode(
            dict(engine="google_scholar_author", author_id="5xF9k-4AAAAJ", hl="en", api_key=key))
    else:
        if old.get("source") == "Google Scholar":
            raise ValueError("Missing configured Scholar key")
        url = "https://api.semanticscholar.org/graph/v1/author/2350512621?fields=citationCount,hIndex"
    with urllib.request.urlopen(url, timeout=30) as response:
        new = metrics(json.load(response), bool(key))
    if old.get("citations") and not new["citations"]:
        raise ValueError("Unexpected zero count")
    new["updated"] = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    dest.write_text(json.dumps(new, indent=2) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("Metrics unavailable or invalid. Retaining the previous data.") from None
