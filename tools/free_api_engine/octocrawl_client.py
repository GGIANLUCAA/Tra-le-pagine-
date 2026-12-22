"""Opt-in client for Octocrawl 0.8.13. No remote fallback, no automatic crawl.

Use only reviewed public URLs; keep the server bound to loopback.
"""
import json
import urllib.request
from urllib.parse import urlsplit

API = "http://127.0.0.1:8787/v1/scrape"
FORMATS = ("markdown", "links", "images", "tables")
MAX_BYTES = 8_000_000


def scrape(url, *, allowed_hosts, whole_page=False, timeout=20):
    target = urlsplit(url)
    if (target.scheme != "https" or not target.hostname
            or target.hostname.lower() not in allowed_hosts
            or target.username or target.password or target.port not in (None, 443)):
        raise ValueError("Only explicitly approved public HTTPS hosts are allowed")
    if not 1 <= timeout <= 30:
        raise ValueError("Timeout must be 1..30 seconds")
    payload = {"url": url, "formats": list(FORMATS), "fastMode": True,
               "onlyMainContent": not whole_page, "timeout": timeout * 1000}
    request = urllib.request.Request(
        API, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    # Local-only client, no environment proxy or redirects from the local API.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=timeout + 5) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Response exceeds configured size cap")
    result = json.loads(raw)
    if result.get("status") != "success" or not (result.get("markdown") or "").strip():
        raise ValueError("Extraction not verified: " + str(result.get("status")))
    final_url = (result.get("evidence") or {}).get("finalUrl")
    if not final_url or urlsplit(final_url).hostname not in allowed_hosts:
        raise ValueError("Unapproved or missing final host")
    if any(not isinstance(result.get(k), list) for k in FORMATS[1:]):
        raise ValueError("Unexpected extraction schema")
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--allow-host", required=True, action="append")
    parser.add_argument("--whole-page", action="store_true")
    args = parser.parse_args()
    print(json.dumps(scrape(args.url, allowed_hosts=set(args.allow_host),
                            whole_page=args.whole_page), ensure_ascii=False))
