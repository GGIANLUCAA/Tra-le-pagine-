"""Read-only Meta Page identity check. Never publishes or prints tokens."""
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    token = os.environ.get("META_PAGE_ACCESS_TOKEN", "")
    page = os.environ.get("META_PAGE_ID", "")
    version = os.environ.get("META_GRAPH_API_VERSION", "")
    if not token or not re.fullmatch(r"[0-9]+", page) or not re.fullmatch(r"v[0-9]+\.[0-9]+", version):
        print("BLOCKED: configure protected Page token, numeric Page ID and explicit API version.")
        return 2
    req = Request(f"https://graph.facebook.com/{version}/me?fields=id,name",
                  headers={"Authorization": "Bearer " + token, "Accept": "application/json"}, method="GET")
    try:
        with build_opener(NoRedirect()).open(req, timeout=20) as response:
            data = json.loads(response.read(65536))
    except HTTPError as error:
        print(f"BLOCKED: Meta HTTP {error.code}; review token, permissions or rate limits.")
        return 3
    except (URLError, OSError, ValueError):
        print("BLOCKED: transport or invalid response. No retry.")
        return 3
    if not isinstance(data, dict) or str(data.get("id", "")) != page:
        print("BLOCKED: token does not identify configured Page.")
        return 4
    print("PASS: configured Page identity matches. Publishing permission and monetization NOT verified.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
