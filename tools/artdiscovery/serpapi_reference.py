"""Optional SerpApi reference-only pilot. No scheduled calls, asset fetch or publication."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

class Hold(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request_json(endpoint, key, params=None):
    if endpoint not in ("account.json", "search.json"):
        raise Hold("ENDPOINT_NOT_ALLOWED")
    if not key or any(c.isspace() for c in key):
        raise Hold("SECRET_MISSING_OR_INVALID")
    query = urlencode({**(params or {}), "api_key": key})
    request = Request("https://serpapi.com/" + endpoint + "?" + query,
                      headers={"Accept": "application/json", "User-Agent": "ArtDiscovery/2"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise Hold("RESPONSE_TOO_LARGE")
        data = json.loads(raw)
    except Hold:
        raise
    except HTTPError as exc:
        raise Hold("HTTP_" + str(exc.code)) from None
    except Exception:
        raise Hold("REQUEST_UNCONFIRMED_NO_RETRY") from None
    if not isinstance(data, dict) or data.get("error"):
        raise Hold("PROVIDER_RESPONSE_ERROR")
    return data

def quota(account):
    fields = ("searches_per_month", "plan_searches_left", "total_searches_left",
              "this_hour_searches", "account_rate_limit_per_hour")
    values = {k: account.get(k) for k in fields}
    if any(type(v) is not int or v < 0 for v in values.values()):
        raise Hold("QUOTA_UNVERIFIED")
    price = account.get("plan_monthly_price")
    if type(price) not in (int, float) or price != 0:
        raise Hold("FREE_PLAN_NOT_VERIFIED")
    if account.get("account_status") != "Active":
        raise Hold("ACCOUNT_NOT_ACTIVE")
    if min(values["plan_searches_left"], values["total_searches_left"]) <= 10:
        raise Hold("MONTHLY_RESERVE")
    if values["this_hour_searches"] >= values["account_rate_limit_per_hour"]:
        raise Hold("HOURLY_LIMIT")
    return values

def safe_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return None
    try:
        u = urlsplit(value)
        if u.scheme != "https" or not u.hostname or u.username or u.password:
            return None
        if u.port not in (None, 443) or "." not in u.hostname:
            return None
        # References only; do not retain query parameters or signed image URLs.
        return urlunsplit(("https", u.hostname, u.path or "/", "", ""))
    except ValueError:
        return None

def references(doc, term, limit=20):
    if type(limit) is not int or not 1 <= limit <= 20:
        raise Hold("RESULT_LIMIT")
    meta = doc.get("search_metadata")
    if not isinstance(meta, dict) or meta.get("status") != "Success":
        raise Hold("SEARCH_NOT_CONFIRMED")
    results = doc.get("images_results")
    if results is None:
        results = doc.get("image_results")
    if not isinstance(results, list):
        raise Hold("RESULT_SCHEMA_UNKNOWN")
    rows = {}
    for item in results:
        if not isinstance(item, dict):
            continue
        url = safe_url(item.get("link"))
        title = item.get("title")
        if not url or not isinstance(title, str) or not title.strip():
            continue
        # Multiple results on one page remain separate candidates by title.
        ident = "serpapi:" + hashlib.sha256((url + "\n" + title.strip()).encode()).hexdigest()
        rows.setdefault(ident, {"id": ident, "title": title.strip()[:400],
            "artist": None, "date": None, "source": "SERPAPI",
            "source_url": url, "download_allowed": False, "rights_evidence": None,
            "analysis_status": "NOT_RUN", "publication_status": "HOLD",
            "discovery_term": term})
        if len(rows) >= limit:
            break
    return list(rows.values())

def pilot(key, term=None, allow_search=False, transport=request_json):
    # The account endpoint is free. Never return the raw account payload.
    status = quota(transport("account.json", key))
    if term is None:
        return {"mode": "quota_only", "quota": status, "search_requests": 0}
    if not allow_search or not isinstance(term, str) or not 1 <= len(term.strip()) <= 160:
        raise Hold("EXPLICIT_BOUNDED_SEARCH_REQUIRED")
    # At most one search per explicit invocation; no retry or paid-plan fallback.
    response = transport("search.json", key, {"engine": "google_images",
        "q": term.strip() + " painting museum collection", "no_cache": "false"})
    return {"mode": "reference_only", "quota_before": status, "search_requests": 1,
            "items": references(response, term.strip())}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query")
    parser.add_argument("--allow-search", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.query is not None and not args.out:
        parser.error("search requires a private output file")
    if args.out and args.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("output must be outside repository")
    try:
        data = pilot(os.environ.get("SERPAPI_API_KEY", ""), args.query, args.allow_search)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2)
        print(json.dumps({"mode": data["mode"], "search_requests": data["search_requests"],
            "reference_count": len(data.get("items", [])), "quota_gate": "PASS"}))
    except Hold as exc:
        print("SERPAPI_HOLD", str(exc))
        raise SystemExit(2)
    except Exception:
        print("SERPAPI_HOLD OUTPUT_UNCONFIRMED_NO_RETRY")
        raise SystemExit(2)

if __name__ == "__main__":
    main()
