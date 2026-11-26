"""VisioneVideo Meta authentication. Derive a fresh Page token for each operation.
No write calls, refresh purchases, or persistent Page token storage.
Never print token values, API response bodies, or request URLs.
"""
import json
import os
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

PAGE_ID = "1510949542095441"
APP_ID = "1684414079853867"
REQUIRED = {"pages_show_list", "pages_read_engagement", "pages_manage_posts"}
WARN_SECONDS = 14 * 86400

class MetaAuthError(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def _get(version, path, token, params):
    if not re.fullmatch(r"v\d+\.\d+", version):
        raise MetaAuthError("INVALID_GRAPH_VERSION")
    if not re.fullmatch(r"[A-Za-z0-9_/]+", path):
        raise MetaAuthError("INVALID_GRAPH_PATH")
    url = "https://graph.facebook.com/" + version + "/" + path + "?" + urlencode(params)
    req = Request(url, headers={"Authorization": "Bearer " + token, "Accept": "application/json"})
    try:
        with build_opener(NoRedirect()).open(req, timeout=20) as response:
            data = json.loads(response.read(4 * 1024 * 1024))
        if not isinstance(data, dict) or "error" in data:
            raise MetaAuthError("INVALID_GRAPH_RESPONSE")
        return data
    except HTTPError as exc:
        try:
            error = json.loads(exc.read(65536)).get("error", {})
            code, sub = int(error.get("code", 0)), int(error.get("error_subcode", 0))
        except Exception:
            code, sub = 0, 0
        raise MetaAuthError(f"HTTP_{exc.code}_CODE_{code}_SUB_{sub}") from None
    except (URLError, OSError, ValueError, TypeError):
        raise MetaAuthError("GRAPH_READ_UNAVAILABLE") from None

def _pages(version, path, token, fields):
    seen = set()
    cursor = None
    for _ in range(50):
        params = {"fields": fields, "limit": 100}
        if cursor:
            params["after"] = cursor
        data = _get(version, path, token, params)
        rows = data.get("data")
        if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows):
            raise MetaAuthError("INVALID_PAGED_RESPONSE")
        yield from rows
        paging = data.get("paging") or {}
        if not paging.get("next"):
            return
        cursor = (paging.get("cursors") or {}).get("after")
        if not cursor or cursor in seen:
            raise MetaAuthError("INCOMPLETE_PAGINATION")
        seen.add(cursor)
    raise MetaAuthError("PAGINATION_LIMIT")

def _inspect(version, auth, token, kind):
    data = _get(version, "debug_token", auth, {"input_token": token}).get("data", {})
    if not isinstance(data, dict) or data.get("is_valid") is not True:
        raise MetaAuthError(kind + "_INVALID")
    if str(data.get("app_id")) != APP_ID or data.get("type") != kind:
        raise MetaAuthError(kind + "_APP_OR_TYPE_MISMATCH")
    scopes = set(data.get("scopes") or [])
    if not REQUIRED <= scopes:
        raise MetaAuthError(kind + "_REQUIRED_SCOPE_MISSING")
    report = {}
    for field in ("expires_at", "data_access_expires_at"):
        value = data.get(field)
        if type(value) is not int or value < 0:
            raise MetaAuthError(kind + "_LIFETIME_UNKNOWN")
        if value and value <= time.time():
            raise MetaAuthError(kind + "_EXPIRED")
        report[field] = value
        report[field + "_warning"] = bool(value and value - time.time() <= WARN_SECONDS)
    return report

def resolve_page_token():
    """Return (version, ephemeral Page token, sanitized lifetime report). Fail closed."""
    version = os.environ.get("META_GRAPH_API_VERSION", "")
    user = os.environ.get("META_USER_ACCESS_TOKEN2", "")
    if os.environ.get("META_PAGE_ID") != PAGE_ID or not user:
        raise MetaAuthError("PRIMARY_CONFIGURATION_MISSING")
    user_info = _inspect(version, user, user, "USER")
    matches = [x for x in _pages(version, "me/accounts", user, "id,access_token,tasks")
               if str(x.get("id")) == PAGE_ID]
    if len(matches) != 1 or not matches[0].get("access_token"):
        raise MetaAuthError("PAGE_TOKEN_NOT_RESOLVED")
    token = matches[0]["access_token"]
    # GitHub masking is a runner command; never put the derived token in receipts.
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + token, flush=True)
    if str(_get(version, "me", token, {"fields": "id"}).get("id")) != PAGE_ID:
        raise MetaAuthError("PAGE_ID_MISMATCH")
    page_info = _inspect(version, user, token, "PAGE")
    return version, token, {"source": "META_USER_ACCESS_TOKEN2_DERIVED_PAGE",
                            "user": user_info, "page": page_info}

def audit_calendar(version, token):
    """Complete native Meta read, not an authorization to write."""
    return {edge: list(_pages(version, PAGE_ID + "/" + edge, token,
                              "id,message,created_time"))
            for edge in ("published_posts", "scheduled_posts")}
