"""Prepare the first 100 original Met photos locally, without any HF writes."""
import json
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError

from archive_v2 import met
from originals_plan import plan
from originals_verify import run
from hf_transfer import transfer

TERMS = ("surrealism", "grotesque", "children", "woman", "old man",
         "mother and child", "landscape", "domestic life", "night", "symbolism")
LIMIT=100
MAX_PAGES=3
BYTE_CAP=500_000_000

def prepare(directory, *, search=met, verify_run=run, dry_transfer=transfer):
    records={}
    errors=[]
    stop=False
    for page in range(1, MAX_PAGES+1):
        for term in TERMS:
            try:
                for row in islice(search(term,page,20),20):
                    records.setdefault(row["id"],row)
            except (HTTPError, URLError, ValueError) as exc:
                errors.append({"term":term,"page":page,"error":type(exc).__name__,"http":getattr(exc,"code",None)})
                if getattr(exc,"code",None) in (403,429):
                    stop=True
                    break
            if plan({"records":list(records.values())},LIMIT)["eligible"]>=LIMIT:
                stop=True
                break
        if stop:
            break
    selected=plan({"records":list(records.values())},LIMIT)
    receipts=verify_run(selected,directory,limit=LIMIT,budget=BYTE_CAP)
    # No fresh account snapshot: do not substitute a historical screenshot.
    result=dry_transfer({},receipts,directory,apply=False)
    return {"catalog_count":len(records),"candidate_count":selected["eligible"],
            "selected":selected["selected"],"source_errors":errors,
            "originals":receipts,"storage_gate":result,"cloud_photo_writes":0,
            "images_persisted":False,"publication_authorized":False}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error("report must be outside repository")
    with TemporaryDirectory(prefix="hf-pilot-local-") as directory:
        result=prepare(Path(directory))
        args.out.parent.mkdir(parents=True,exist_ok=True)
        args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("HF_LOCAL_PILOT",json.dumps({"selected":result["selected"],
        "distinct_originals":result["originals"]["distinct_originals"],
        "source_bytes":result["originals"]["source_bytes_received"],
        "storage_status":result["storage_gate"]["status"],
        "reasons":result["storage_gate"]["reasons"],"cloud_photo_writes":0}))
    if result["originals"]["distinct_originals"]!=LIMIT:
        raise SystemExit(2)
