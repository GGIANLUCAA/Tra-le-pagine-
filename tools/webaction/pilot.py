"""WebAction pilot: deterministic fixture and bounded public read-only browser probes."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from acquire import acquire

TARGETS = {
    "example": ("https://example.com/", "Example Domain"),
    "iana": ("https://www.iana.org/domains/reserved", "IANA"),
    "met": ("https://collectionapi.metmuseum.org/public/collection/v1/objects/436535", "objectID"),
    "met_image": ("https://collectionapi.metmuseum.org/public/collection/v1/objects/436535", "objectID"),
}
FIXTURE = """<label for="name">Name</label><input id="name">
<button onclick="document.querySelector('#result').textContent=document.querySelector('#name').value">Confirm</button>
<p id="result"></p><input type="file" id="upload">
<a download="sample.txt" href="data:text/plain,webaction-pilot">Download</a>"""

def met_record(payload):
    if not isinstance(payload, dict) or type(payload.get("objectID")) is not int or payload["objectID"] != 436535:
        raise ValueError("unexpected MET object identity")
    fields = ("title", "artistDisplayName", "objectDate", "objectURL", "primaryImage", "primaryImageSmall")
    record = {key: payload.get(key, "") for key in fields}
    if not all(isinstance(v, str) and len(v) <= 4096 for v in record.values()) or not record["title"].strip():
        raise ValueError("invalid catalog metadata")
    if type(payload.get("isPublicDomain")) is not bool:
        raise ValueError("missing public-domain metadata")
    return {"source": "Metropolitan Museum of Art", "objectID": payload["objectID"],
            **record, "isPublicDomain": payload["isPublicDomain"],
            "rights_review": "pending", "artistic_review": "pending"}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["all", *TARGETS], default="all")
    args = parser.parse_args()
    out = Path("evidence")
    out.mkdir(exist_ok=True)
    report = {"fixture": {}, "external": {}, "status": "FAILED"}
    def save():
        (out / "report.json").write_text(json.dumps(report, indent=2))
    save()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                context = browser.new_context(accept_downloads=True, service_workers="block")
                context.route("**/*", lambda route: route.abort())
                page = context.new_page()
                page.set_default_timeout(10000)
                page.set_content(FIXTURE)
                page.get_by_label("Name").fill("WebAction")
                page.get_by_role("button", name="Confirm").click()
                assert page.locator("#result").inner_text() == "WebAction", "fixture fill/click"
                report["fixture"]["fill_click"] = True
                save()
                with page.expect_download() as event:
                    page.get_by_role("link", name="Download").click()
                path = out / "sample.txt"
                event.value.save_as(path)
                assert path.read_bytes() == b"webaction-pilot", "fixture download content"
                report["fixture"]["download_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                page.locator("#upload").set_input_files(path)
                assert page.locator("#upload").evaluate("(el) => el.files[0].name") == "sample.txt", "fixture file selection"
                report["fixture"]["file_selection"] = True
                page.screenshot(path=str(out / "local.png"))
                context.close()
                save()
                names = ["example", "iana", "met", "met_image"] if args.target == "all" else [args.target]
                for name in names:
                    url, marker = TARGETS[name]
                    host = urlsplit(url).hostname
                    result = {"status": "FAILED", "target": name}
                    report["external"][name] = result
                    ctx = browser.new_context(service_workers="block", accept_downloads=False)
                    def guard(route):
                        u = urlsplit(route.request.url)
                        if (u.scheme == "https" and u.hostname == host and u.port in (None, 443)
                                and route.request.method in ("GET", "HEAD")):
                            route.continue_()
                        else:
                            route.abort()
                    ctx.route("**/*", guard)
                    page = ctx.new_page()
                    page.set_default_timeout(8000)
                    try:
                        response = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                        result["http_status"] = response.status if response else None
                        result["final_host"] = urlsplit(page.url).hostname
                        result["marker_present"] = marker.lower() in page.locator("body").inner_text(timeout=8000).lower()
                        if response and response.ok and result["final_host"] == host and result["marker_present"]:
                            if name in ("met", "met_image"):
                                record = met_record(response.json())
                                (out / "met-record.json").write_text(json.dumps(record, ensure_ascii=False, indent=2))
                                result["catalog_record"] = record
                                if name == "met_image":
                                    result["image"] = acquire(record, out)
                                    (out / "met-image.json").write_text(json.dumps(result["image"], indent=2))
                            page.screenshot(path=str(out / (name + ".png")))
                            result["status"] = "PASSED"
                    except Exception as exc:
                        result["error_type"] = type(exc).__name__
                        result["error"] = str(exc)[:500]
                    finally:
                        ctx.close()
                        save()
                report["status"] = "PASSED" if any(v["status"] == "PASSED" for v in report["external"].values()) else "HOLD_EXTERNAL"
            finally:
                browser.close()
    except Exception as exc:
        report["error_type"] = type(exc).__name__
        report["error"] = str(exc)[:500]
        raise
    finally:
        save()
        print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASSED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
