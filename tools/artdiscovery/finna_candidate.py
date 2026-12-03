"""Candidate Finna adapter. Reference discovery only, no asset requests.

Keep outside the active source registry until a bounded live probe verifies
the response. Official API: https://api.finna.fi/v1/search
"""
from urllib.parse import quote

import pilot


def finna(term, page, limit, api=pilot.api):
    if type(page) is not int or not 1 <= page <= 100:
        raise ValueError("invalid Finna page")
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("invalid Finna limit")
    doc = api("https://api.finna.fi/v1/search", {
        "lookfor": term, "type": "AllFields", "page": page, "limit": limit,
        "lng": "en-gb", "filter[]": 'format:"0/Image/"',
        "field[0]": "id", "field[1]": "title", "field[2]": "institutions",
    })
    if doc.get("status") != "OK" or not isinstance(doc.get("records"), list):
        raise ValueError("invalid Finna response")
    seen = set()
    for item in doc["records"]:
        key, title = item.get("id"), item.get("title")
        if not isinstance(key, str) or not key.strip() or len(key) > 512:
            continue
        if not isinstance(title, str) or not title.strip() or key in seen:
            continue
        seen.add(key)
        yield {"id": "finna:" + key, "title": title, "source": "Finna",
               "source_url": "https://www.finna.fi/Record/" + quote(key, safe=""),
               "download_allowed": False, "rights_evidence": None,
               "institutions": item.get("institutions", [])}
        if len(seen) >= limit:
            break
